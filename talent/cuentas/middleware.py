import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import urlencode

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento

from . import mfa
from .sesiones import CLAVE_VERSION

CLAVE_ACTIVIDAD = "ultima_actividad"


def _rutas_estaticas():
    return settings.STATIC_URL if settings.STATIC_URL.startswith("/") else f"/{settings.STATIC_URL}"


class VersionSesionMiddleware:
    """Cierra la sesión si la cuenta subió su `version_sesion` (desactivada, MFA restablecido…)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            version = request.session.get(CLAVE_VERSION)
            if version is None:
                request.session[CLAVE_VERSION] = request.user.version_sesion
            elif version != request.user.version_sesion:
                logout(request)
        return self.get_response(request)


class ExpiracionSesionMiddleware:
    """Cierra la sesión tras un tiempo sin uso: 30 min administradores y operador, 8 h docentes (FR-021)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            ahora = int(time.time())
            limite = (
                settings.INACTIVIDAD_ADMIN
                if mfa.es_obligatoria(request.user)
                else settings.INACTIVIDAD_DOCENTE
            )
            ultima = request.session.get(CLAVE_ACTIVIDAD)
            if ultima is not None and ahora - ultima > limite:
                usuario = request.user
                logout(request)
                registrar_evento(Evento.Accion.SESION_VENCIDA, request=request, actor=usuario)
                messages.info(request, "Tu sesión venció por inactividad. Vuelve a entrar.")
                return redirect(settings.LOGIN_URL)
            request.session[CLAVE_ACTIVIDAD] = ahora
        return self.get_response(request)


class SegundoPasoMiddleware:
    """Exige la verificación en dos pasos antes de cualquier otra página (FR-008, research R6).

    El panel de plataforma no está exento: el operador también la necesita.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and not self._exenta(request.path):
            if mfa.requiere_segundo_paso(request.user) and not mfa.sesion_verificada(request):
                if mfa.dispositivo_confirmado(request.user) is None:
                    destino = reverse("cuentas:configurar_mfa")
                else:
                    destino = (
                        f"{reverse('cuentas:verificar_mfa')}?{urlencode({'next': request.get_full_path()})}"
                    )
                if getattr(request, "htmx", False):
                    respuesta = HttpResponse(status=204)
                    respuesta["HX-Redirect"] = destino
                    return respuesta
                return redirect(destino)
        return self.get_response(request)

    @staticmethod
    def _exenta(ruta):
        # Solo las páginas exactas de verificar y configurar: desactivar el MFA o regenerar códigos
        # (/cuenta/seguridad/…) exige haber pasado el segundo paso.
        exactas = {
            reverse("cuentas:verificar_mfa"),
            reverse("cuentas:configurar_mfa"),
            reverse("cuentas:salir"),
        }
        return ruta in exactas or ruta.startswith((_rutas_estaticas(), "/invitacion/", "/clave/recuperar/"))
