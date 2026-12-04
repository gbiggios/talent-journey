"""FR-010/FR-011 · Control de nombres y RUT en los textos libres (research R6)."""

import pytest

from talent.clases.services.textos import TextoIdentifica, normalizar, revisar
from talent.colegios.contexto import en_colegio

from .fabricas import crear_anio, crear_estudiante, crear_taller, inscribir


@pytest.fixture
def taller(colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a)
    inscribir(taller, crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto Pérez"))
    inscribir(taller, crear_estudiante(colegio_a, nombres="María José", apellidos="Núñez Rojas"))
    return taller


def _revisar(taller, texto):
    with en_colegio(taller.colegio):
        revisar(taller, texto=texto)


def test_normalizar_quita_tildes_y_signos():
    assert normalizar("  MARTÍNA,   Soto! ") == " martina soto "


@pytest.mark.parametrize(
    "texto",
    [
        "Hoy Martina Soto dirigió el ensayo",
        "felicitar a martína SOTO.",
        "La alumna (Martina  Soto) faltó",
        "Ayudó María Núñez con los atriles",
    ],
)
def test_nombre_y_apellido_de_un_inscrito_se_rechaza(taller, texto):
    with pytest.raises(TextoIdentifica) as error:
        _revisar(taller, texto)
    assert "Usa sus iniciales" in str(error.value) and error.value.campo == "texto"


@pytest.mark.parametrize(
    "texto",
    [
        "Martina tocó muy bien",  # nombre suelto: no se rechaza (evita falsos positivos)
        "M. S. dirigió el ensayo",
        "Tomás Reyes vino de visita",  # no está inscrito en el taller
        "Llamar al 912345678",
        "Ensayo de 16:00 a 17:30 en la sala 2",
    ],
)
def test_textos_permitidos(taller, texto):
    _revisar(taller, texto)


@pytest.mark.parametrize("rut", ["12.345.678-5", "12345678-k", "9.876.543 - 2"])
def test_rut_se_rechaza(taller, rut):
    with pytest.raises(TextoIdentifica, match="incluye un RUT"):
        _revisar(taller, f"El estudiante {rut} faltó")


def test_dado_de_baja_ya_no_cuenta(colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a)
    inscripcion = inscribir(taller, crear_estudiante(colegio_a, nombres="Tomás", apellidos="Reyes"))
    with en_colegio(colegio_a):
        inscripcion.activa = False
        inscripcion.save()
    _revisar(taller, "Tomás Reyes se cambió de taller")
