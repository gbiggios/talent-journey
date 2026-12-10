"""US3 · Alertas de baja asistencia (spec 006, FR-007)."""

from datetime import date

import pytest
from django.urls import reverse

from talent.catalogos.models import Estudiante, Inscripcion
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia
from talent.reportes.services import UMBRAL, umbral_de

from .conftest import entrar
from .fabricas import crear_anio, crear_clase, crear_estudiante, crear_taller, inscribir, registrar


def _con_asistencia(taller, apellidos, presentes, ausentes):
    """Un inscrito con `presentes` y `ausentes` en clases de junio de 2025."""
    estudiante = crear_estudiante(taller.colegio, apellidos=apellidos)
    inscribir(taller, estudiante)
    with en_colegio(taller.colegio):
        clases = list(taller.clases.order_by("fecha"))
    for _ in range(presentes + ausentes - len(clases)):
        clases.append(crear_clase(taller, fecha=date(2025, 6, len(clases) + 1)))
    for i, clase in enumerate(clases[: presentes + ausentes]):
        registrar(clase, estudiante, presente=i < presentes)
    return estudiante


@pytest.fixture
def taller(colegio_a):
    return crear_taller(colegio_a, anio=crear_anio(colegio_a, 2025), nombre="Orquesta")


def _alertas(cliente, usuario, **parametros):
    entrar(cliente, usuario)
    return cliente.get(reverse("reportes:alertas"), parametros).context["alertas"]


def test_bajo_el_umbral_del_mas_bajo_al_mas_alto(cliente, admin_a, taller):
    _con_asistencia(taller, "Sesenta", 3, 2)
    _con_asistencia(taller, "Mitad", 2, 2)
    _con_asistencia(taller, "Bien", 4, 0)
    assert [f["apellidos"] for f in _alertas(cliente, admin_a)] == ["Mitad", "Sesenta"]


def test_con_menos_de_tres_clases_no_hay_alerta(cliente, admin_a, taller):
    _con_asistencia(taller, "Recien", 0, 2)
    assert _alertas(cliente, admin_a) == []


def test_el_umbral_se_ajusta(cliente, admin_a, taller):
    _con_asistencia(taller, "Sesenta", 3, 2)
    _con_asistencia(taller, "Mitad", 2, 2)
    assert [f["apellidos"] for f in _alertas(cliente, admin_a, umbral=55)] == ["Mitad"]


@pytest.mark.parametrize("texto", ["abc", "0", "101", "", None, "-5"])
def test_umbral_invalido_usa_el_de_defecto(texto):
    assert umbral_de(texto) == UMBRAL


def test_bajas_e_inactivos_no_aparecen(cliente, admin_a, taller, colegio_a):
    baja = _con_asistencia(taller, "Baja", 1, 3)
    inactivo = _con_asistencia(taller, "Inactivo", 1, 3)
    _con_asistencia(taller, "Activo", 1, 3)
    with en_colegio(colegio_a):
        Inscripcion.objects.filter(estudiante=baja).update(activa=False)
        Estudiante.objects.filter(pk=inactivo.pk).update(activo=False)
    assert [f["apellidos"] for f in _alertas(cliente, admin_a)] == ["Activo"]


def test_el_docente_solo_ve_las_de_sus_talleres(cliente, docente_a, taller, colegio_a):
    propio = crear_taller(
        colegio_a, anio=taller.anio, nombre="Propio", docente=Membresia.objects.get(usuario=docente_a)
    )
    _con_asistencia(propio, "DeMiTaller", 1, 3)
    _con_asistencia(taller, "DeOtroTaller", 1, 3)
    assert [f["apellidos"] for f in _alertas(cliente, docente_a)] == ["DeMiTaller"]


def test_la_pantalla_muestra_el_taller_y_las_ausencias(cliente, admin_a, taller):
    _con_asistencia(taller, "Mitad", 2, 2)
    entrar(cliente, admin_a)
    html = cliente.get(reverse("reportes:alertas")).content.decode()
    assert "Mitad" in html and "Orquesta" in html and "50 %" in html
