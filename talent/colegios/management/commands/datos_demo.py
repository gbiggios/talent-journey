"""Datos de demostración 100 % sintéticos (FR-027, plan §2.7). Nunca usar con personas reales.

Crea dos colegios ficticios, un administrador y un docente en cada uno, un monitor con membresía en ambos y
algunas salas. Los correos usan el dominio reservado ejemplo.cl.
"""

import os
import secrets

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from talent.catalogos.models import Sala
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Colegio, Membresia

ADMIN = Membresia.Rol.ADMIN_COLEGIO
DOCENTE = Membresia.Rol.DOCENTE

COLEGIOS = {
    "Colegio Los Aromos": ["Gimnasio", "Sala de Música", "Laboratorio"],
    "Colegio Altamira": ["Gimnasio", "Biblioteca"],
}
USUARIOS = [
    ("admin.aromos@ejemplo.cl", "Carolina Fuentes", [("Colegio Los Aromos", ADMIN)]),
    ("docente.aromos@ejemplo.cl", "Rodrigo Vera", [("Colegio Los Aromos", DOCENTE)]),
    ("admin.altamira@ejemplo.cl", "Paula Ibáñez", [("Colegio Altamira", ADMIN)]),
    ("docente.altamira@ejemplo.cl", "Tomás Reyes", [("Colegio Altamira", DOCENTE)]),
    ("monitor@ejemplo.cl", "Andrea Molina", [("Colegio Los Aromos", DOCENTE), ("Colegio Altamira", DOCENTE)]),
]


class Command(BaseCommand):
    help = "Crea colegios, usuarios y salas de demostración (solo datos sintéticos)."

    @transaction.atomic
    def handle(self, *args, **options):
        Usuario = get_user_model()
        if Usuario.objects.filter(email=USUARIOS[0][0]).exists():
            self.stdout.write("Los datos de demostración ya existen.")
            return

        clave = os.environ.get("DEMO_PASSWORD") or secrets.token_urlsafe(12)
        colegios = {}
        for nombre, salas in COLEGIOS.items():
            colegio = Colegio.objects.create(nombre=nombre)
            colegios[nombre] = colegio
            with en_colegio(colegio):
                for sala in salas:
                    Sala.objects.create(nombre=sala)

        for email, nombre, membresias in USUARIOS:
            usuario = Usuario.objects.create_user(email=email, nombre=nombre, password=clave)
            for colegio, rol in membresias:
                Membresia.objects.create(usuario=usuario, colegio=colegios[colegio], rol=rol)

        self.stdout.write(self.style.SUCCESS("Datos de demostración creados."))
        for email, _, _ in USUARIOS:
            self.stdout.write(f"  {email}")
        self.stdout.write(f"Contraseña de todos: {clave}")
