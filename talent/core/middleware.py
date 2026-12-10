import ipaddress

from django.conf import settings


class IPRealMiddleware:
    """IP del cliente detrás del proxy de confianza (spec 010, R4).

    Solo si la conexión viene de un proxy listado en `PROXIES_CONFIABLES` se reemplaza `REMOTE_ADDR` por la
    cabecera `X-Real-IP` que ese proxy escribe. Así la auditoría y django-axes (que lee solo `REMOTE_ADDR`)
    ven la IP real, y un cliente no puede elegir la suya enviando la cabecera directamente.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.META.get("REMOTE_ADDR") in settings.PROXIES_CONFIABLES:
            ip_real = _ip_valida(request.META.get("HTTP_X_REAL_IP", ""))
            if ip_real:
                request.META["REMOTE_ADDR"] = ip_real
        return self.get_response(request)


def _ip_valida(texto):
    """La IP de la cabecera, o None si no es una IP (p. ej. dos cabeceras unidas por coma)."""
    try:
        return str(ipaddress.ip_address(texto.strip()))
    except ValueError:
        return None


class PermissionsPolicyMiddleware:
    """Desactiva APIs del navegador que la plataforma no usa (cámara, micrófono, ubicación…) (plan §6)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.headers.setdefault("Permissions-Policy", settings.PERMISSIONS_POLICY)
        return response
