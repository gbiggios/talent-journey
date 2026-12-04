from django.conf import settings


class PermissionsPolicyMiddleware:
    """Desactiva APIs del navegador que la plataforma no usa (cámara, micrófono, ubicación…) (plan §6)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.headers.setdefault("Permissions-Policy", settings.PERMISSIONS_POLICY)
        return response
