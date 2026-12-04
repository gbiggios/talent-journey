"""Datos de demostración 100 % sintéticos (FR-027, plan §2.7). Nunca usar con personas reales.

Crea dos colegios ficticios, un administrador y un docente en cada uno, un monitor con membresía en ambos,
algunas salas y, por colegio, el año 2026 activo con talleres, horarios y estudiantes inscritos (spec 003).
Los correos usan el dominio reservado ejemplo.cl. Los estudiantes no llevan RUT ni correo: un RUT
"inventado" podría ser el de una persona real.
"""

import os
import secrets
from datetime import date, time

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from talent.catalogos.models import AnioEscolar, BloqueHorario, Estudiante, Inscripcion, Sala, Taller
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

LUN, MAR, MIE, JUE, VIE = 1, 2, 3, 4, 5
# colegio → [(taller, objetivo, sala, correo del docente, cupo, [(día, inicio, fin)])]
TALLERES = {
    "Colegio Los Aromos": [
        (
            "Orquesta",
            "Tocar repertorio en conjunto y presentarse a fin de semestre.",
            "Sala de Música",
            "docente.aromos@ejemplo.cl",
            20,
            [(LUN, "16:00", "17:30"), (MIE, "16:00", "17:30")],
        ),
        (
            "Básquetbol",
            "Desarrollar técnica y juego en equipo.",
            "Gimnasio",
            "monitor@ejemplo.cl",
            15,
            [(MAR, "16:00", "17:30"), (JUE, "16:00", "17:30")],
        ),
        (
            "Robótica",
            "Diseñar y programar robots simples.",
            "Laboratorio",
            "docente.aromos@ejemplo.cl",
            12,
            [(VIE, "15:00", "16:30")],
        ),
    ],
    "Colegio Altamira": [
        (
            "Ajedrez",
            "Aprender aperturas y pensamiento estratégico.",
            "Biblioteca",
            "docente.altamira@ejemplo.cl",
            None,
            [(MAR, "16:00", "17:00")],
        ),
        (
            "Fútbol",
            "Mejorar condición física y juego colectivo.",
            "Gimnasio",
            "monitor@ejemplo.cl",
            18,
            [(LUN, "16:00", "17:30"), (MIE, "16:00", "17:30")],
        ),
    ],
}
NOMBRES = [
    "Martina",
    "Tomás",
    "Florencia",
    "Benjamín",
    "Josefa",
    "Vicente",
    "Emilia",
    "Agustín",
    "Isidora",
    "Maximiliano",
    "Antonella",
    "Joaquín",
]
APELLIDOS = ["Soto", "Muñoz", "Rojas", "Díaz", "Pérez", "Contreras", "Silva", "Morales", "Araya", "Espinoza"]
CURSOS = ["5°A", "5°B", "6°A", "7°B"]
ESTUDIANTES_POR_COLEGIO = {"Colegio Los Aromos": 24, "Colegio Altamira": 12}


class Command(BaseCommand):
    help = "Crea colegios, usuarios y salas de demostración (solo datos sintéticos)."

    @transaction.atomic
    def handle(self, *args, **options):
        Usuario = get_user_model()
        if Usuario.objects.filter(email=USUARIOS[0][0]).exists():
            self.stdout.write("Los usuarios de demostración ya existen.")
            self._catalogos()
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

        self._catalogos()
        self.stdout.write(self.style.SUCCESS("Datos de demostración creados."))
        for email, _, _ in USUARIOS:
            self.stdout.write(f"  {email}")
        self.stdout.write(f"Contraseña de todos: {clave}")

    def _catalogos(self):
        """Año 2026, talleres, estudiantes e inscripciones, solo en colegios demo que aún no tienen años."""
        for nombre, talleres in TALLERES.items():
            colegio = Colegio.objects.filter(nombre=nombre).first()
            if colegio is None:
                continue
            with en_colegio(colegio):
                if AnioEscolar.objects.exists():
                    continue
                anio = AnioEscolar.objects.create(
                    anio=2026,
                    inicio=date(2026, 3, 2),
                    termino=date(2026, 12, 11),
                    estado=AnioEscolar.Estado.ACTIVO,
                )
                salas = {s.nombre: s for s in Sala.objects.all()}
                docentes = {m.usuario.email: m for m in Membresia.objects.filter(colegio=colegio)}
                creados = []
                for taller_nombre, objetivo, sala, docente, cupo, bloques in talleres:
                    taller = Taller.objects.create(
                        anio=anio,
                        nombre=taller_nombre,
                        objetivo=objetivo,
                        cupo=cupo,
                        sala=salas[sala],
                        docente=docentes[docente],
                    )
                    for dia, inicio, fin in bloques:
                        BloqueHorario.objects.create(
                            taller=taller,
                            dia=dia,
                            inicio=time.fromisoformat(inicio),
                            fin=time.fromisoformat(fin),
                        )
                    creados.append(taller)
                ahora = timezone.now()
                for i in range(ESTUDIANTES_POR_COLEGIO[nombre]):
                    estudiante = Estudiante.objects.create(
                        nombres=NOMBRES[i % len(NOMBRES)],
                        apellidos=f"{APELLIDOS[i % 10]} {APELLIDOS[(i * 3 + 1) % 10]}",
                        curso=CURSOS[i % len(CURSOS)],
                    )
                    # Ningún taller demo comparte día con otro, así que no hay choques de horario.
                    for taller in creados[i % len(creados) :: 2]:
                        if taller.cupo is None or taller.inscripciones.count() < taller.cupo:
                            Inscripcion.objects.create(taller=taller, estudiante=estudiante, alta=ahora)
            self.stdout.write(f"  {nombre}: año 2026, {len(talleres)} talleres y estudiantes de ejemplo.")
