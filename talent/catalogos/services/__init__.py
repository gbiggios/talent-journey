"""Servicios de catálogos: reglas de negocio separadas de las vistas (constitución X).

`from talent.catalogos import services` sigue exponiendo los servicios de salas (spec 001).
"""

from .salas import NombreDuplicado, cambiar_estado_sala, crear_sala, renombrar_sala

__all__ = ["NombreDuplicado", "cambiar_estado_sala", "crear_sala", "renombrar_sala"]
