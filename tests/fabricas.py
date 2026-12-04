"""Fábricas de datos de dominio para las pruebas (solo datos sintéticos, FR-027)."""

from datetime import date, time

from django.utils import timezone

from talent.catalogos.models import AnioEscolar, BloqueHorario, Estudiante, Inscripcion, Sala, Taller
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia

from .conftest import DOCENTE, crear_usuario

_contador = {"n": 0}


def _n():
    _contador["n"] += 1
    return _contador["n"]


def crear_anio(colegio, anio=2026, estado=AnioEscolar.Estado.ACTIVO):
    with en_colegio(colegio):
        return AnioEscolar.objects.create(
            anio=anio, inicio=date(anio, 3, 1), termino=date(anio, 12, 15), estado=estado
        )


def crear_estudiante(colegio, nombres=None, apellidos="Prueba", curso="5°B", rut=None, correo=None):
    with en_colegio(colegio):
        return Estudiante.objects.create(
            nombres=nombres or f"Estudiante{_n()}", apellidos=apellidos, curso=curso, rut=rut, correo=correo
        )


def docente_de(colegio):
    usuario = crear_usuario(f"docente{_n()}@ejemplo.cl", "Docente Fábrica", (colegio, DOCENTE))
    return Membresia.objects.get(usuario=usuario, colegio=colegio)


def crear_taller(colegio, anio=None, nombre=None, sala=None, docente=None, cupo=None, bloques=()):
    """`bloques`: tuplas (día, "HH:MM", "HH:MM")."""
    with en_colegio(colegio):
        anio = anio or AnioEscolar.objects.filter(estado=AnioEscolar.Estado.ACTIVO).first()
        sala = sala or Sala.objects.create(nombre=f"Sala {_n()}")
        taller = Taller.objects.create(
            anio=anio,
            nombre=nombre or f"Taller {_n()}",
            objetivo="Objetivo de prueba",
            cupo=cupo,
            sala=sala,
            docente=docente or docente_de(colegio),
        )
        for dia, inicio, fin in bloques:
            BloqueHorario.objects.create(
                taller=taller, dia=dia, inicio=time.fromisoformat(inicio), fin=time.fromisoformat(fin)
            )
        return taller


def inscribir(taller, estudiante):
    with en_colegio(taller.colegio):
        return Inscripcion.objects.create(taller=taller, estudiante=estudiante, alta=timezone.now())


def taller_completo(colegio):
    """Año activo + taller con un bloque (para la matriz)."""
    with en_colegio(colegio):
        anio = AnioEscolar.objects.filter(estado=AnioEscolar.Estado.ACTIVO).first()
    anio = anio or crear_anio(colegio)
    return crear_taller(colegio, anio=anio, bloques=[(1, "16:00", "17:00")])
