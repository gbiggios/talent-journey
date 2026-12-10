"""US1 y US2 · Informe por período y asistencia de un estudiante (spec 006, FR-001 a FR-006)."""

from datetime import date

import pytest
from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import Inscripcion
from talent.clases.models import Asistencia, Clase
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia
from talent.reportes import services as servicio

from .conftest import entrar
from .fabricas import crear_anio, crear_clase, crear_estudiante, crear_taller, inscribir, registrar

SALUD = Asistencia.Motivo.SALUD


def _anio_pasado(colegio, **kwargs):
    """Año 2025 completo: todas sus clases ya ocurrieron, sin importar el día en que corren las pruebas."""
    return crear_anio(colegio, 2025, **kwargs)


def _taller_con_abril_y_mayo(colegio, **kwargs):
    """Un estudiante: presente el 7-4, ausente por salud el 14-4 y sin informar el 5-5."""
    taller = crear_taller(colegio, anio=_anio_pasado(colegio), **kwargs)
    estudiante = crear_estudiante(colegio, nombres="Martina", apellidos="Soto")
    inscribir(taller, estudiante)
    registrar(crear_clase(taller, fecha=date(2025, 4, 7)), estudiante)
    registrar(crear_clase(taller, fecha=date(2025, 4, 14)), estudiante, presente=False, motivo=SALUD)
    registrar(crear_clase(taller, fecha=date(2025, 5, 5)), estudiante, presente=False)
    return taller, estudiante


def _informe(taller, periodo):
    with en_colegio(taller.colegio):
        return servicio.informe_taller(taller, periodo)


# --- Período ------------------------------------------------------------------------------------------------


def test_solo_cuentan_las_clases_del_periodo(colegio_a):
    taller, _ = _taller_con_abril_y_mayo(colegio_a)
    abril = _informe(taller, servicio.periodo_del_mes(taller.anio, 4))
    (fila,) = abril["filas"]
    assert (fila["presentes"], fila["justificadas"], fila["sin_justificar"], fila["total"]) == (1, 1, 0, 2)
    assert fila["porcentaje"] == abril["porcentaje"] == 50 and abril["registradas"] == 2
    anio = _informe(taller, servicio.periodo_entre(taller.anio, taller.anio.inicio, taller.anio.termino))
    assert anio["filas"][0]["sin_justificar"] == 1 and anio["porcentaje"] == 33


def test_el_informe_general_por_mes(cliente, admin_a, colegio_a):
    taller, _ = _taller_con_abril_y_mayo(colegio_a, nombre="Orquesta")
    crear_clase(taller, fecha=date(2025, 4, 21))  # pendiente
    crear_clase(taller, fecha=date(2025, 4, 28), suspendida=True)
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("reportes:general"), {"mes": 4})
    (fila,) = respuesta.context["talleres"]
    assert (fila["registradas"], fila["pendientes"], fila["suspendidas"], fila["porcentaje"]) == (2, 1, 1, 50)
    assert respuesta.context["periodo"].desde == date(2025, 4, 1)
    assert "Orquesta" in respuesta.content.decode()


def test_el_mes_se_recorta_al_anio(colegio_a):
    anio = _anio_pasado(colegio_a, inicio=date(2025, 3, 10))
    assert servicio.periodo_del_mes(anio, 3).desde == date(2025, 3, 10)
    assert servicio.periodo_del_mes(anio, 12).hasta == date(2025, 12, 15)
    with pytest.raises(servicio.PeriodoInvalido):
        servicio.periodo_del_mes(anio, 1)


@pytest.mark.parametrize(
    ("desde", "hasta", "mensaje"),
    [
        ("2025-05-01", "2025-04-01", "anterior a la de inicio"),
        ("2024-12-01", "2025-04-01", "dentro del año escolar 2025"),
        ("2025-04-01", "2026-01-31", "dentro del año escolar 2025"),
    ],
)
def test_periodo_invalido_muestra_error_y_el_de_defecto(cliente, admin_a, colegio_a, desde, hasta, mensaje):
    taller, _ = _taller_con_abril_y_mayo(colegio_a)
    entrar(cliente, admin_a)
    respuesta = cliente.get(
        reverse("reportes:taller", kwargs={"pk": taller.pk}), {"desde": desde, "hasta": hasta}
    )
    assert respuesta.status_code == 200
    assert mensaje in respuesta.content.decode()
    assert respuesta.context["periodo"] == servicio.periodo_por_defecto(taller.anio)


def test_la_baja_queda_marcada_y_sigue_contando(cliente, admin_a, colegio_a):
    taller, estudiante = _taller_con_abril_y_mayo(colegio_a)
    with en_colegio(colegio_a):
        Inscripcion.objects.filter(estudiante=estudiante).update(activa=False)
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("reportes:taller", kwargs={"pk": taller.pk}))
    (fila,) = respuesta.context["filas"]
    assert fila["baja"] and fila["total"] == 3
    assert 'text-bg-secondary">Baja</span>' in respuesta.content.decode()


def test_sin_registros_muestra_guion(cliente, admin_a, colegio_a):
    crear_taller(colegio_a, anio=_anio_pasado(colegio_a))
    entrar(cliente, admin_a)
    html = cliente.get(reverse("reportes:general")).content.decode()
    assert '<div class="fs-3" data-prueba="porcentaje">—</div>' in html


# --- Quién ve qué -------------------------------------------------------------------------------------------


def test_el_docente_solo_ve_sus_talleres(cliente, docente_a, colegio_a):
    anio = _anio_pasado(colegio_a)
    propio = crear_taller(
        colegio_a, anio=anio, nombre="Taller Propio", docente=Membresia.objects.get(usuario=docente_a)
    )
    ajeno = crear_taller(colegio_a, anio=anio, nombre="Taller Ajeno")
    entrar(cliente, docente_a)
    html = cliente.get(reverse("reportes:general")).content.decode()
    assert "Taller Propio" in html and "Taller Ajeno" not in html
    assert cliente.get(reverse("reportes:taller", kwargs={"pk": propio.pk})).status_code == 200
    assert cliente.get(reverse("reportes:taller", kwargs={"pk": ajeno.pk})).status_code == 404
    assert Evento.objects.filter(
        accion=Evento.Accion.ACCESO_ROL_DENEGADO, recurso_id=str(ajeno.pk), actor=docente_a
    ).exists()


def test_el_informe_no_trae_talleres_de_otro_colegio(cliente, admin_a, colegio_a, colegio_b):
    _anio_pasado(colegio_a)
    crear_taller(colegio_b, anio=_anio_pasado(colegio_b), nombre="Taller del Colegio B")
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("reportes:general"))
    assert respuesta.context["talleres"] == []
    assert "Taller del Colegio B" not in respuesta.content.decode()


def test_el_menu_lleva_a_reportes(cliente, admin_a, docente_a, colegio_a):
    _anio_pasado(colegio_a)
    for usuario in (admin_a, docente_a):
        entrar(cliente, usuario)
        assert (
            reverse("reportes:general")
            in cliente.get(reverse("colegios:panel"), follow=True).content.decode()
        )


# --- US2: asistencia de un estudiante -----------------------------------------------------------------------


def _clases(taller, presentes, ausentes):
    dias = iter(range(1, 29))
    for _ in range(presentes):
        yield crear_clase(taller, fecha=date(2025, 6, next(dias))), True
    for _ in range(ausentes):
        yield crear_clase(taller, fecha=date(2025, 6, next(dias))), False


def test_asistencia_del_estudiante_en_todos_sus_talleres(cliente, admin_a, colegio_a):
    anio = _anio_pasado(colegio_a)
    uno, otro = crear_taller(colegio_a, anio=anio), crear_taller(colegio_a, anio=anio)
    estudiante = crear_estudiante(colegio_a)
    for taller, presentes, ausentes in ((uno, 3, 1), (otro, 1, 2)):
        inscribir(taller, estudiante)
        for clase, presente in _clases(taller, presentes, ausentes):
            registrar(clase, estudiante, presente=presente)
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("estudiantes:detalle", kwargs={"pk": estudiante.pk}))
    porcentajes = {i.taller_id: a["porcentaje"] for i, a in respuesta.context["filas"]}
    assert porcentajes == {uno.pk: 75, otro.pk: 33}
    html = respuesta.content.decode()
    assert 'data-prueba="total-2025">57 %</div>' in html  # 4 de 7
    assert '<span class="badge text-bg-danger" title="Bajo 75 %">33 %</span>' in html  # 3 clases o más


def test_estudiante_sin_registros_muestra_guion(cliente, admin_a, colegio_a):
    taller = crear_taller(colegio_a, anio=_anio_pasado(colegio_a))
    estudiante = crear_estudiante(colegio_a)
    inscribir(taller, estudiante)
    entrar(cliente, admin_a)
    html = cliente.get(reverse("estudiantes:detalle", kwargs={"pk": estudiante.pk})).content.decode()
    assert "Sin asistencia registrada" in html and "0 %" not in html


def test_una_clase_suspendida_con_asistencia_no_cuenta(colegio_a):
    """La v1 dejaba pasar lista en clases suspendidas (A-41); esos datos llegarán al importar (spec 007)."""
    taller, _ = _taller_con_abril_y_mayo(colegio_a)
    with en_colegio(colegio_a):
        Clase.objects.filter(fecha=date(2025, 4, 14)).update(suspendida=True, motivo_suspension="otro")
    abril = _informe(taller, servicio.periodo_del_mes(taller.anio, 4))
    assert abril["filas"][0]["total"] == 1 and abril["porcentaje"] == 100
    assert (abril["registradas"], abril["suspendidas"]) == (1, 1)
