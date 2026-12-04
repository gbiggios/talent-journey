"""Cierre de sesiones de una cuenta (spec 002, research R10)."""

from django.db.models import F

CLAVE_VERSION = "version_sesion"


def cerrar_sesiones(usuario):
    """Invalida todas las sesiones abiertas de la cuenta.

    VersionSesionMiddleware las cierra en su siguiente petición. Se usa al desactivar una cuenta o
    restablecer su verificación en dos pasos (el cambio de clave ya las invalida por sí solo).
    """
    type(usuario).objects.filter(pk=usuario.pk).update(version_sesion=F("version_sesion") + 1)
