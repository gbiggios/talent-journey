"""Páginas de error propias, en español y sin detalles técnicos (constitución, principio VIII)."""

from django.http import HttpResponse
from django.template import loader


def _pagina(plantilla, status):
    # Se renderiza sin RequestContext: debe funcionar aunque falle la base de datos o la sesión.
    return HttpResponse(loader.get_template(plantilla).render({}), status=status)


def error_403(request, exception=None):
    return _pagina("errores/403.html", 403)


def error_404(request, exception=None):
    return _pagina("errores/404.html", 404)


def error_500(request):
    return _pagina("errores/500.html", 500)


def csrf_fallido(request, reason=""):
    return _pagina("errores/csrf.html", 403)
