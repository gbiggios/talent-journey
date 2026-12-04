"""US1 · Períodos sin clases y generar clases (FR-001–FR-003)."""

from datetime import timedelta

from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import AnioEscolar
from talent.clases.models import Clase, PeriodoSinClases
from talent.colegios.contexto import en_colegio

from .conftest import entrar
from .fabricas import (
    crear_anio,
    crear_anio_en_curso,
    crear_clase,
    crear_estudiante,
    crear_periodo,
    crear_taller,
    inscribir,
    registrar,
)

LUNES_MIERCOLES = [(1, "16:00", "17:30"), (3, "16:00", "17:30")]


def _lunes(desde):
    return desde + timedelta(days=(7 - desde.weekday()) % 7)


def _clases(taller):
    with en_colegio(taller.colegio):
        return list(Clase.objects.filter(taller=taller).order_by("fecha", "inicio"))


def _generar(cliente, url, desde, hasta):
    datos = {"generar-desde": desde.isoformat(), "generar-hasta": hasta.isoformat()}
    return cliente.enviar(url, datos, follow=True).content.decode()


# --- Períodos sin clases ----------------------------------------------------------------------------------


def test_crear_y_quitar_periodo(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    entrar(cliente, admin_a)
    datos = {"desde": anio.inicio + timedelta(days=30), "hasta": anio.inicio + timedelta(days=40)}
    html = cliente.enviar(
        reverse("calendario:nuevo", kwargs={"pk": anio.pk}),
        {**datos, "descripcion": "Vacaciones"},
        follow=True,
    ).content.decode()
    assert "«Vacaciones» registrado." in html
    with en_colegio(colegio_a):
        periodo = PeriodoSinClases.objects.get()
    cliente.enviar(reverse("calendario:quitar", kwargs={"pk": periodo.pk}))
    with en_colegio(colegio_a):
        assert not PeriodoSinClases.objects.exists()
    assert Evento.objects.filter(accion=Evento.Accion.PERIODO_SIN_CLASES_QUITADO).exists()


def test_periodo_invalido_o_fuera_del_anio(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    entrar(cliente, admin_a)
    url = reverse("calendario:nuevo", kwargs={"pk": anio.pk})
    al_reves = {"desde": anio.termino, "hasta": anio.inicio, "descripcion": "x"}
    assert "igual o posterior" in cliente.enviar(url, al_reves).content.decode()
    fuera = {"desde": anio.termino, "hasta": anio.termino + timedelta(days=3), "descripcion": "x"}
    assert "dentro del año escolar" in cliente.enviar(url, fuera).content.decode()
    with en_colegio(colegio_a):
        assert not PeriodoSinClases.objects.exists()


def test_periodo_suspende_las_clases_sin_asistencia(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    fecha = anio.inicio + timedelta(days=10)
    libre = crear_clase(taller, fecha=fecha)
    con_asistencia = crear_clase(taller, fecha=fecha, inicio="18:00", fin="19:00")
    registrar(con_asistencia, inscribir(taller, crear_estudiante(colegio_a)).estudiante)
    entrar(cliente, admin_a)
    datos = {"desde": fecha, "hasta": fecha, "descripcion": "Feriado"}
    html = cliente.enviar(
        reverse("calendario:nuevo", kwargs={"pk": anio.pk}), datos, follow=True
    ).content.decode()
    assert "Se suspendieron 1 clases" in html
    libre.refresh_from_db()
    con_asistencia.refresh_from_db()
    assert libre.suspendida and libre.motivo_suspension == Clase.Motivo.FERIADO
    assert not con_asistencia.suspendida


# --- Generar ----------------------------------------------------------------------------------------------


def test_generar_un_taller_por_su_horario(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio, bloques=LUNES_MIERCOLES)
    lunes = _lunes(anio.inicio)
    entrar(cliente, admin_a)
    html = _generar(
        cliente, reverse("clases:generar", kwargs={"pk": taller.pk}), lunes, lunes + timedelta(days=27)
    )
    assert "Se crearon 8 clases." in html
    clases = _clases(taller)
    assert [c.fecha.isoweekday() for c in clases] == [1, 3] * 4
    assert all((f"{c.inicio:%H:%M}", f"{c.fin:%H:%M}") == ("16:00", "17:30") for c in clases)


def test_generar_omite_feriados_y_no_duplica(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio, bloques=LUNES_MIERCOLES)
    lunes = _lunes(anio.inicio)
    crear_periodo(anio, lunes + timedelta(days=7))  # el segundo lunes
    url = reverse("clases:generar", kwargs={"pk": taller.pk})
    entrar(cliente, admin_a)
    primera = _generar(cliente, url, lunes, lunes + timedelta(days=27))
    assert "Se crearon 7 clases." in primera and "1 caían en períodos sin clases" in primera
    segunda = _generar(cliente, url, lunes, lunes + timedelta(days=27))
    assert "Se crearon 0 clases." in segunda and "7 ya existían" in segunda
    assert len(_clases(taller)) == 7


def test_generar_todos_los_talleres_del_anio(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    uno = crear_taller(colegio_a, anio=anio, bloques=[(1, "16:00", "17:00")])
    otro = crear_taller(colegio_a, anio=anio, bloques=[(2, "16:00", "17:00")])
    crear_taller(colegio_a, anio=anio)  # sin horario
    lunes = _lunes(anio.inicio)
    entrar(cliente, admin_a)
    html = _generar(
        cliente, reverse("calendario:generar", kwargs={"pk": anio.pk}), lunes, lunes + timedelta(days=13)
    )
    assert "Se crearon 4 clases en 2 talleres." in html and "1 talleres no tienen horario." in html
    assert len(_clases(uno)) == 2 and len(_clases(otro)) == 2
    assert Evento.objects.filter(accion=Evento.Accion.CLASES_GENERADAS, recurso_id=str(anio.pk)).exists()


def test_generar_fuera_del_anio_se_rechaza(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio, bloques=LUNES_MIERCOLES)
    entrar(cliente, admin_a)
    url = reverse("clases:generar", kwargs={"pk": taller.pk})
    assert "dentro del año escolar" in _generar(cliente, url, anio.inicio - timedelta(days=7), anio.inicio)
    assert "igual o posterior" in _generar(cliente, url, anio.termino, anio.inicio)
    assert _clases(taller) == []


def test_generar_sin_horario_inactivo_o_anio_cerrado(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    sin_horario = crear_taller(colegio_a, anio=anio, nombre="Sin Horario")
    inactivo = crear_taller(colegio_a, anio=anio, bloques=LUNES_MIERCOLES)
    with en_colegio(colegio_a):
        inactivo.activo = False
        inactivo.save()
    cerrado = crear_anio(colegio_a, 2020, AnioEscolar.Estado.CERRADO)
    del_cerrado = crear_taller(colegio_a, anio=cerrado, bloques=LUNES_MIERCOLES)
    entrar(cliente, admin_a)

    def generar(taller, anio):
        return _generar(
            cliente, reverse("clases:generar", kwargs={"pk": taller.pk}), anio.inicio, anio.termino
        )

    assert "«Sin Horario» no tiene horario" in generar(sin_horario, anio)
    assert "está desactivado" in generar(inactivo, anio)
    assert "está cerrado" in generar(del_cerrado, cerrado)
    with en_colegio(colegio_a):
        assert not Clase.objects.exists()


def test_docente_no_ve_el_calendario(cliente, docente_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    entrar(cliente, docente_a)
    assert cliente.get(reverse("calendario:lista", kwargs={"pk": anio.pk})).status_code == 403
