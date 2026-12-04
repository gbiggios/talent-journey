"""Verificación en dos pasos con TOTP (spec 002, research R2; plan de seguridad §5).

- El secreto se guarda cifrado (CampoCifrado) y los códigos de recuperación solo como HMAC.
- Anti-repetición: no se acepta un código de un paso TOTP igual o anterior al último usado.
- 5 fallos seguidos bloquean el segundo paso por 15 minutos.
"""

import hmac
import secrets
import string

import pyotp
import segno
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.colegios.models import Membresia

from .models import CodigoRecuperacion, DispositivoTOTP
from .sesiones import cerrar_sesiones

PASO_SEGUNDOS = 30
CLAVE_SESION = "mfa_verificado"
# Minúsculas y dígitos sin los caracteres ambiguos l, 1, o, 0, i.
_ALFABETO_CODIGOS = "".join(c for c in string.ascii_lowercase + string.digits if c not in "l1o0i")


class SegundoPasoBloqueado(Exception):
    """Demasiados códigos incorrectos: el segundo paso está bloqueado temporalmente."""


def es_obligatoria(usuario):
    """Obligatoria para el operador y para quien administra al menos un colegio (FR-007)."""
    return usuario.is_superuser or (
        Membresia.objects.vigentes().filter(usuario=usuario, rol=Membresia.Rol.ADMIN_COLEGIO).exists()
    )


def dispositivo_confirmado(usuario):
    return DispositivoTOTP.objects.filter(usuario=usuario, confirmado=True).first()


def requiere_segundo_paso(usuario):
    return es_obligatoria(usuario) or dispositivo_confirmado(usuario) is not None


def sesion_verificada(request):
    dispositivo = dispositivo_confirmado(request.user)
    return dispositivo is not None and request.session.get(CLAVE_SESION) == str(dispositivo.pk)


def _marcar_verificada(request, dispositivo):
    request.session.cycle_key()  # nueva llave de sesión al subir de nivel de autenticación
    request.session[CLAVE_SESION] = str(dispositivo.pk)


# --- Configuración ----------------------------------------------------------------------------------------


def iniciar_configuracion(usuario):
    """Devuelve el dispositivo sin confirmar del usuario (creándolo si no existe)."""
    dispositivo, _ = DispositivoTOTP.objects.get_or_create(
        usuario=usuario, defaults={"secreto": pyotp.random_base32()}
    )
    return dispositivo


def uri_aprovisionamiento(dispositivo):
    return pyotp.TOTP(dispositivo.secreto).provisioning_uri(
        name=dispositivo.usuario.email, issuer_name=settings.MFA_EMISOR
    )


def qr_svg(dispositivo):
    """Código QR como SVG en línea: sin scripts ni recursos externos (compatible con la CSP)."""
    return segno.make(uri_aprovisionamiento(dispositivo), error="m").svg_inline(scale=5, border=2)


@transaction.atomic
def confirmar(request, dispositivo, codigo):
    """Activa el dispositivo si el código es correcto. Devuelve los códigos de recuperación o None."""
    dispositivo = DispositivoTOTP.objects.select_for_update().get(pk=dispositivo.pk)
    if not _codigo_totp_valido(dispositivo, codigo):
        registrar_evento(Evento.Accion.MFA_FALLIDO, request=request, resultado=Evento.Resultado.DENEGADO)
        return None
    dispositivo.confirmado = True
    dispositivo.save(update_fields=["confirmado", "ultimo_paso", "fallos", "bloqueado_hasta"])
    codigos = generar_codigos(request, dispositivo.usuario)
    _marcar_verificada(request, dispositivo)
    registrar_evento(Evento.Accion.MFA_ACTIVADO, request=request)
    return codigos


# --- Verificación -----------------------------------------------------------------------------------------


def _normalizar(codigo):
    return "".join(codigo.split()).replace("-", "").lower()


def _codigo_totp_valido(dispositivo, codigo, ahora=None):
    """Verifica un TOTP con tolerancia de ±1 paso, anti-repetición y bloqueo por fallos."""
    ahora = ahora or timezone.now()
    if dispositivo.bloqueado_hasta and dispositivo.bloqueado_hasta > ahora:
        raise SegundoPasoBloqueado
    codigo = _normalizar(codigo)
    totp = pyotp.TOTP(dispositivo.secreto)
    paso_actual = int(ahora.timestamp()) // PASO_SEGUNDOS
    if codigo.isdigit() and len(codigo) == 6:
        for paso in (paso_actual - 1, paso_actual, paso_actual + 1):
            if paso > dispositivo.ultimo_paso and hmac.compare_digest(totp.at(paso * PASO_SEGUNDOS), codigo):
                dispositivo.ultimo_paso = paso
                dispositivo.fallos = 0
                dispositivo.bloqueado_hasta = None
                return True
    _registrar_fallo(dispositivo, ahora)
    return False


def _registrar_fallo(dispositivo, ahora):
    dispositivo.fallos += 1
    if dispositivo.fallos >= settings.MFA_MAX_FALLOS:
        dispositivo.bloqueado_hasta = ahora + settings.MFA_BLOQUEO
        dispositivo.fallos = 0
    dispositivo.save(update_fields=["fallos", "bloqueado_hasta"])


@transaction.atomic
def verificar(request, codigo):
    """Segundo paso de un inicio de sesión: TOTP o código de recuperación. Devuelve True si pasa."""
    dispositivo = DispositivoTOTP.objects.select_for_update().get(usuario=request.user, confirmado=True)
    if _codigo_totp_valido(dispositivo, codigo):
        dispositivo.save(update_fields=["ultimo_paso", "fallos", "bloqueado_hasta"])
    elif _usar_codigo_recuperacion(request, dispositivo, codigo):
        dispositivo.fallos = 0
        dispositivo.save(update_fields=["fallos"])
    else:
        registrar_evento(Evento.Accion.MFA_FALLIDO, request=request, resultado=Evento.Resultado.DENEGADO)
        return False
    _marcar_verificada(request, dispositivo)
    registrar_evento(Evento.Accion.MFA_VERIFICADO, request=request)
    return True


# --- Códigos de recuperación ------------------------------------------------------------------------------


def _hash_codigo(codigo):
    return salted_hmac(
        "talent.cuentas.codigo_recuperacion", _normalizar(codigo), algorithm="sha256"
    ).hexdigest()


def _usar_codigo_recuperacion(request, dispositivo, codigo):
    marcado = CodigoRecuperacion.objects.filter(
        usuario=dispositivo.usuario, codigo_hash=_hash_codigo(codigo), usado_en__isnull=True
    ).update(usado_en=timezone.now())
    if marcado:
        registrar_evento(Evento.Accion.CODIGO_RECUPERACION_USADO, request=request)
    return bool(marcado)


def generar_codigos(request, usuario):
    """Reemplaza los códigos de recuperación y devuelve los nuevos en claro (se muestran una sola vez)."""
    codigos = []
    for _ in range(settings.MFA_CODIGOS_RECUPERACION):
        crudo = "".join(secrets.choice(_ALFABETO_CODIGOS) for _ in range(8))
        codigos.append(f"{crudo[:4]}-{crudo[4:]}")
    with transaction.atomic():
        CodigoRecuperacion.objects.filter(usuario=usuario).delete()
        CodigoRecuperacion.objects.bulk_create(
            CodigoRecuperacion(usuario=usuario, codigo_hash=_hash_codigo(c)) for c in codigos
        )
    registrar_evento(Evento.Accion.CODIGOS_RECUPERACION_GENERADOS, request=request, actor=usuario)
    return codigos


# --- Desactivar y restablecer -----------------------------------------------------------------------------


def _borrar(usuario):
    DispositivoTOTP.objects.filter(usuario=usuario).delete()
    CodigoRecuperacion.objects.filter(usuario=usuario).delete()


def desactivar(request):
    """El propio usuario la desactiva; solo si no es obligatoria para él (FR-007)."""
    if es_obligatoria(request.user):
        raise PermissionError("La verificación en dos pasos es obligatoria para tu cuenta.")
    _borrar(request.user)
    request.session.pop(CLAVE_SESION, None)
    registrar_evento(Evento.Accion.MFA_DESACTIVADO, request=request)


def restablecer(request, usuario):
    """El operador la restablece ante una pérdida total (FR-011).

    Borra el dispositivo y los códigos, y cierra las sesiones abiertas de la cuenta.
    """
    _borrar(usuario)
    cerrar_sesiones(usuario)
    registrar_evento(
        Evento.Accion.MFA_RESTABLECIDO, request=request, recurso_tipo="usuario", recurso_id=str(usuario.pk)
    )
