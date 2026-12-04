from axes.signals import user_locked_out
from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from talent.auditoria.models import Evento
from talent.auditoria.services import hmac_identificador, registrar_evento

from .sesiones import CLAVE_VERSION


@receiver(user_logged_in)
def sesion_iniciada(sender, request, user, **kwargs):
    request.session[CLAVE_VERSION] = user.version_sesion
    registrar_evento(Evento.Accion.SESION_INICIADA, request=request, actor=user)


@receiver(user_logged_out)
def sesion_cerrada(sender, request, user, **kwargs):
    if user is not None:
        registrar_evento(Evento.Accion.SESION_CERRADA, request=request, actor=user)


@receiver(user_login_failed)
def sesion_fallida(sender, credentials, request=None, **kwargs):
    correo = (credentials.get("username") or credentials.get("email") or "").strip().lower()
    actor = get_user_model().objects.filter(email=correo).first() if correo else None
    registrar_evento(
        Evento.Accion.SESION_FALLIDA,
        request=request,
        actor=actor,
        resultado=Evento.Resultado.DENEGADO,
        # Nunca el correo en claro: solo su huella, para detectar intentos repetidos.
        detalle={"correo_hmac": hmac_identificador(correo)} if correo else {},
    )


@receiver(user_locked_out)
def cuenta_bloqueada(sender, request, username, ip_address, **kwargs):
    registrar_evento(
        Evento.Accion.CUENTA_BLOQUEADA,
        request=request,
        resultado=Evento.Resultado.DENEGADO,
        detalle={"correo_hmac": hmac_identificador(username or "")},
    )
