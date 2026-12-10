"""Invitaciones a un colegio (spec 002, research R5).

El enlace lleva un token de 256 bits; la base solo guarda su SHA-256. Al aceptar todavía no hay
colegio activo, así que la invitación se busca con `sin_aislamiento` (este es uno de los módulos
autorizados, ver tests/test_aislamiento.py) y todo lo demás ocurre dentro de
`en_colegio(invitacion.colegio)`.
"""

import hashlib
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import hmac_identificador, registrar_evento
from talent.colegios.contexto import en_colegio, plataforma, requerir_colegio_actual
from talent.colegios.models import Invitacion, Membresia


class YaEsMiembro(Exception):
    """La persona ya tiene una membresía activa en el colegio."""


class InvitacionInvalida(Exception):
    """Token inexistente, usado, revocado, vencido o de un colegio suspendido (mismo error para todos)."""


class CuentaExistente(Exception):
    """El correo invitado ya tiene cuenta: hay que aceptar entrando con ella."""


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _nuevo_token():
    token = secrets.token_urlsafe(32)
    return token, _hash(token)


def _enviar(request, invitacion, token):
    enlace = request.build_absolute_uri(reverse("cuentas:invitacion", args=[token]))
    cuerpo = render_to_string(
        "correos/invitacion.txt",
        {
            "colegio": invitacion.colegio.nombre,
            "rol": invitacion.get_rol_display(),
            "enlace": enlace,
            "horas": int(settings.INVITACION_VIGENCIA.total_seconds() // 3600),
        },
    )
    send_mail(
        f"Te invitaron a {invitacion.colegio.nombre} en Talent Journey", cuerpo, None, [invitacion.email]
    )


def invitar(request, email, rol, colegio=None):
    """Crea (o renueva) la invitación y envía el correo. `colegio` explícito solo para el operador."""
    email = email.strip().lower()
    colegio = colegio or requerir_colegio_actual()
    with en_colegio(colegio):
        if Membresia.objects.filter(colegio=colegio, usuario__email=email, activa=True).exists():
            raise YaEsMiembro
        with transaction.atomic():
            ahora = timezone.now()
            # Solo una invitación abierta por correo: la anterior queda revocada.
            Invitacion.objects.filter(email=email, aceptada_en__isnull=True, revocada_en__isnull=True).update(
                revocada_en=ahora
            )
            token, token_hash = _nuevo_token()
            invitacion = Invitacion.objects.create(
                email=email,
                rol=rol,
                token_hash=token_hash,
                expira=ahora + settings.INVITACION_VIGENCIA,
                creada_por=request.user,
            )
        _enviar(request, invitacion, token)
        registrar_evento(
            Evento.Accion.INVITACION_CREADA,
            request=request,
            colegio=colegio,
            recurso=invitacion,
            detalle={"correo_hmac": hmac_identificador(email), "rol": rol},
        )
    return invitacion


def reenviar(request, invitacion):
    """Nuevo enlace y nuevo plazo; el enlace anterior deja de servir (FR-004)."""
    if invitacion.estado not in (Invitacion.Estado.PENDIENTE, Invitacion.Estado.VENCIDA):
        raise InvitacionInvalida
    token, invitacion.token_hash = _nuevo_token()
    invitacion.expira = timezone.now() + settings.INVITACION_VIGENCIA
    invitacion.save(update_fields=["token_hash", "expira", "modificado"])
    _enviar(request, invitacion, token)
    registrar_evento(Evento.Accion.INVITACION_REENVIADA, request=request, recurso=invitacion)


def revocar(request, invitacion):
    if invitacion.estado in (Invitacion.Estado.PENDIENTE, Invitacion.Estado.VENCIDA):
        invitacion.revocada_en = timezone.now()
        invitacion.save(update_fields=["revocada_en", "modificado"])
        registrar_evento(Evento.Accion.INVITACION_REVOCADA, request=request, recurso=invitacion)


# --- Aceptar ----------------------------------------------------------------------------------------------


def _vigente(invitacion):
    return (
        invitacion is not None
        and invitacion.estado == Invitacion.Estado.PENDIENTE
        and invitacion.colegio.activo
    )


def buscar(request, token):
    """Invitación válida para ese token. Cualquier problema produce el mismo error (no revela la causa)."""
    with plataforma():
        invitacion = (
            Invitacion.sin_aislamiento.select_related("colegio").filter(token_hash=_hash(token)).first()
        )
    if not _vigente(invitacion):
        registrar_evento(
            Evento.Accion.INVITACION_INVALIDA,
            request=request,
            colegio=None,
            resultado=Evento.Resultado.DENEGADO,
        )
        raise InvitacionInvalida
    return invitacion


def tiene_cuenta(invitacion):
    return get_user_model().objects.filter(email=invitacion.email).exists()


@transaction.atomic
def aceptar(request, token, *, usuario=None, nombre="", clave=""):
    """Acepta la invitación una sola vez (bloquea la fila).

    - Sin `usuario`: crea la cuenta con el nombre y la clave elegidos.
    - Con `usuario`: debe ser la cuenta del correo invitado (ya autenticada por quien llama).
    """
    with plataforma():
        invitacion = (
            Invitacion.sin_aislamiento.select_for_update(of=("self",))
            .select_related("colegio")
            .filter(token_hash=_hash(token))
            .first()
        )
    if not _vigente(invitacion):
        raise InvitacionInvalida
    Usuario = get_user_model()
    if usuario is None:
        if Usuario.objects.filter(email=invitacion.email).exists():
            raise CuentaExistente
        usuario = Usuario.objects.create_user(email=invitacion.email, nombre=nombre.strip(), password=clave)
    elif usuario.email != invitacion.email:
        raise InvitacionInvalida

    with en_colegio(invitacion.colegio):
        membresia, creada = Membresia.objects.get_or_create(
            usuario=usuario, colegio=invitacion.colegio, defaults={"rol": invitacion.rol}
        )
        if not creada:  # miembro desactivado al que se vuelve a invitar
            membresia.rol = invitacion.rol
            membresia.activa = True
            membresia.save(update_fields=["rol", "activa"])
        invitacion.aceptada_en = timezone.now()
        invitacion.aceptada_por = usuario
        invitacion.save(update_fields=["aceptada_en", "aceptada_por", "modificado"])
        registrar_evento(
            Evento.Accion.INVITACION_ACEPTADA, request=request, actor=usuario, recurso=invitacion
        )
    return invitacion, usuario
