"""Errores de dominio compartidos por los servicios de catálogos."""


class Rechazo(Exception):
    """Operación rechazada por una regla del dominio; el mensaje se muestra tal cual a la persona."""
