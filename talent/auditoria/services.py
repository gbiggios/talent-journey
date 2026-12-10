import hashlib
import hmac

from django.conf import settings

from talent.colegios.contexto import colegio_actual

from .models import Evento


def hmac_identificador(valor):
    """Huella de un identificador (p. ej. el correo de un login fallido) para correlacionar sin guardarlo."""
    clave = settings.AUDITORIA_HMAC_KEY.encode()
    return hmac.new(clave, valor.strip().lower().encode(), hashlib.sha256).hexdigest()[:32]


def ip_de(request):
    # Detrás del proxy, IPRealMiddleware ya dejó aquí la IP que entregó el proxy de confianza (spec 010).
    return request.META.get("REMOTE_ADDR") if request is not None else None


def registrar_evento(
    accion,
    *,
    request=None,
    actor=None,
    colegio=None,
    recurso=None,
    recurso_tipo="",
    recurso_id="",
    resultado=Evento.Resultado.OK,
    detalle=None,
):
    """Registra un evento de auditoría.

    `detalle` nunca debe llevar datos personales: solo IDs y nombres de campos.
    """
    if actor is None and request is not None and request.user.is_authenticated:
        actor = request.user
    if colegio is None:
        colegio = colegio_actual()
    if recurso is not None:
        recurso_tipo = recurso._meta.model_name
        recurso_id = str(recurso.pk)
    return Evento.objects.create(
        accion=accion,
        actor=actor,
        colegio=colegio,
        recurso_tipo=recurso_tipo,
        recurso_id=str(recurso_id),
        ip=ip_de(request),
        resultado=resultado,
        detalle=detalle or {},
    )
