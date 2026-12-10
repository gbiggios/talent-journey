"""Utilidades de los comandos de plataforma (specs 007 y 008)."""

import uuid

from django.core.management.base import CommandError

from .models import Colegio


def colegio_de(texto):
    """El colegio por UUID o por nombre exacto; si no existe, CommandError."""
    try:
        consulta = Colegio.objects.filter(pk=uuid.UUID(texto))
    except ValueError:
        consulta = Colegio.objects.filter(nombre=texto)
    destino = consulta.first()
    if destino is None:
        raise CommandError(f"No existe el colegio «{texto}».")
    return destino
