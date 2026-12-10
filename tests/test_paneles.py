"""US2 · Paneles con lo de hoy (spec 009, FR-002 a FR-004; F-06, F-07)."""

import re
from datetime import timedelta

from django.urls import reverse

from talent.clases.models import Planificacion
from talent.colegios.models import Membresia

from .conftest import entrar
from .fabricas import (
    crear_anio_en_curso,
    crear_clase,
    crear_estudiante,
    crear_planificacion,
    crear_taller,
    hoy,
    inscribir,
    registrar,
)


def _escenario(colegio, docente):
    anio = crear_anio_en_curso(colegio)
    propio = crear_taller(
        colegio, anio=anio, nombre="Orquesta", docente=Membresia.objects.get(usuario=docente)
    )
    ajeno = crear_taller(colegio, anio=anio, nombre="Robótica")
    estudiante = crear_estudiante(colegio)
    inscribir(propio, estudiante)
    registrar(crear_clase(propio, fecha=hoy()), estudiante)  # hoy, registrada
    crear_clase(propio, fecha=hoy() - timedelta(days=7))  # pendiente
    crear_clase(propio, fecha=hoy() + timedelta(days=3))  # próxima
    crear_clase(ajeno, fecha=hoy() + timedelta(days=2))  # de otro docente
    for dias in (14, 21, 28):
        registrar(
            crear_clase(propio, fecha=hoy() - timedelta(days=dias), inicio="18:00", fin="19:00"),
            estudiante,
            presente=False,
        )
    crear_planificacion(propio, mes=hoy().month, estado=Planificacion.Estado.ENVIADA)
    crear_planificacion(propio, mes=(hoy().month % 12) + 1, estado=Planificacion.Estado.OBSERVADA)
    return propio


def _dato(html, clave):
    return re.search(rf'data-prueba="{clave}">([^<]+)<', html).group(1).strip()


def test_panel_de_la_administradora(cliente, admin_a, docente_a, colegio_a):
    _escenario(colegio_a, docente_a)
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("colegios:panel"))
    i = respuesta.context["i"]
    assert (len(i["hoy"]), i["pendientes"], i["por_revisar"], i["alertas"]) == (1, 1, 1, 1)
    assert i["uso"]["estudiantes"] == 1 and i["uso"]["talleres"] == 2
    html = respuesta.content.decode()
    assert _dato(html, "clases-hoy") == "1" and _dato(html, "pendientes") == "1"
    assert _dato(html, "alertas") == "1" and _dato(html, "por-revisar") == "1"
    assert "Orquesta" in html and reverse("colegios:actividad") in html


def test_panel_del_docente(cliente, docente_a, colegio_a):
    propio = _escenario(colegio_a, docente_a)
    entrar(cliente, docente_a)
    respuesta = cliente.get(reverse("colegios:panel"))
    i = respuesta.context["i"]
    assert [(c.fecha, c.estado_clave) for c in i["proximas"]] == [
        (hoy(), "registrada"),
        (hoy() + timedelta(days=3), "programada"),
    ]
    assert all(c.taller == propio for c in i["proximas"])
    assert i["pendientes"] == 1 and i["alertas"] == 1
    assert [p.estado for p in i["observadas"]] == [Planificacion.Estado.OBSERVADA]
    html = respuesta.content.decode()
    assert "Robótica" not in html and "Corregir" in html


def test_panel_sin_anio_activo(cliente, admin_a):
    entrar(cliente, admin_a)
    assert "Aún no hay un año escolar activo." in cliente.get(reverse("colegios:panel")).content.decode()


def test_pasar_lista_parte_con_todos_presentes(cliente, docente_a, colegio_a):
    """F-07 "todos presentes": así funciona desde la spec 004; esta prueba lo fija."""
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio, docente=Membresia.objects.get(usuario=docente_a))
    estudiantes = [crear_estudiante(colegio_a) for _ in range(3)]
    for estudiante in estudiantes:
        inscribir(taller, estudiante)
    clase = crear_clase(taller, fecha=hoy())
    entrar(cliente, docente_a)
    html = cliente.get(reverse("clases:asistencia", kwargs={"pk": clase.pk})).content.decode()
    for estudiante in estudiantes:
        assert re.search(rf'id="presente_{estudiante.pk}" value="presente" checked', html)
        assert not re.search(rf'id="ausente_{estudiante.pk}" value="ausente" checked', html)
