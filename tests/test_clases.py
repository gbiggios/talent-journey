"""US3 · Administrar cada clase (FR-004–FR-008, FR-016)."""

from datetime import timedelta

from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import AnioEscolar
from talent.clases.models import Clase
from talent.colegios.contexto import en_colegio

from .conftest import crear_sala, entrar
from .fabricas import (
    crear_anio,
    crear_anio_en_curso,
    crear_clase,
    crear_estudiante,
    crear_taller,
    docente_de,
    hoy,
    inscribir,
    registrar,
)


def _clase_existe(clase):
    with en_colegio(clase.colegio):
        return Clase.objects.filter(pk=clase.pk).exists()


def test_lista_ordenada_con_estados(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    futura = crear_clase(taller, fecha=hoy() + timedelta(days=5))
    pendiente = crear_clase(taller, fecha=hoy() - timedelta(days=5))
    registrada = crear_clase(taller, fecha=hoy() - timedelta(days=12))
    crear_clase(taller, fecha=hoy() - timedelta(days=8), suspendida=True)
    registrar(registrada, inscribir(taller, crear_estudiante(colegio_a)).estudiante)
    entrar(cliente, admin_a)
    html = cliente.get(reverse("clases:taller", kwargs={"pk": taller.pk})).content.decode()
    fechas = [f"{c.fecha:%d-%m-%Y}" for c in (registrada, pendiente, futura)]
    assert html.index(fechas[0]) < html.index(fechas[1]) < html.index(fechas[2])
    for estado in ("Con asistencia", "Suspendida: otro", "Pendiente de registrar", "Programada"):
        assert estado in html


def test_clase_extra_y_choques_del_dia(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    sala = crear_sala(colegio_a, "Gimnasio")
    docente = docente_de(colegio_a)
    basquetbol = crear_taller(colegio_a, anio=anio, nombre="Básquetbol", sala=sala)
    voleibol = crear_taller(colegio_a, anio=anio, nombre="Vóleibol", sala=sala)
    ajedrez = crear_taller(colegio_a, anio=anio, nombre="Ajedrez", docente=docente)
    robotica = crear_taller(colegio_a, anio=anio, nombre="Robótica", docente=docente)
    sabado = hoy() + timedelta(days=10)
    crear_clase(basquetbol, fecha=sabado, inicio="16:00", fin="17:00")
    crear_clase(ajedrez, fecha=sabado, inicio="10:00", fin="11:00")
    entrar(cliente, admin_a)

    def nueva(taller, inicio, fin):
        datos = {"fecha": sabado.isoformat(), "inicio": inicio, "fin": fin}
        return cliente.enviar(
            reverse("clases:nueva", kwargs={"pk": taller.pk}), datos, follow=True
        ).content.decode()

    assert "La sala «Gimnasio» ya está ocupada" in nueva(voleibol, "16:30", "17:30")
    assert "«Básquetbol»" in nueva(voleibol, "16:30", "17:30")
    assert "El docente ya dicta «Ajedrez»" in nueva(robotica, "10:30", "11:30")
    assert "posterior a la de inicio" in nueva(voleibol, "18:00", "17:00")
    assert "creada" in nueva(voleibol, "17:00", "18:00")  # solo se toca con la otra: no choca
    assert Evento.objects.filter(accion=Evento.Accion.CLASE_CREADA).count() == 1


def test_editar_fecha_y_hora(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    clase = crear_clase(crear_taller(colegio_a, anio=anio), fecha=hoy() + timedelta(days=3))
    nueva_fecha = hoy() + timedelta(days=4)
    entrar(cliente, admin_a)
    datos = {"fecha": nueva_fecha.isoformat(), "inicio": "15:00", "fin": "16:00"}
    cliente.enviar(reverse("clases:editar", kwargs={"pk": clase.pk}), datos)
    clase.refresh_from_db()
    assert clase.fecha == nueva_fecha and f"{clase.inicio:%H:%M}" == "15:00"
    assert Evento.objects.get(accion=Evento.Accion.CLASE_EDITADA).detalle == {
        "campos": ["fecha", "inicio", "fin"]
    }


def test_suspender_una_vez_y_reactivar(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    clase = crear_clase(crear_taller(colegio_a, anio=anio), fecha=hoy() + timedelta(days=3))
    entrar(cliente, admin_a)
    url = reverse("clases:suspender", kwargs={"pk": clase.pk})
    assert "Clase suspendida." in cliente.enviar(url, {"motivo": "actividad"}, follow=True).content.decode()
    assert "ya estaba suspendida" in cliente.enviar(url, {"motivo": "otro"}, follow=True).content.decode()
    clase.refresh_from_db()
    assert clase.suspendida and clase.motivo_suspension == "actividad"
    assert Evento.objects.filter(accion=Evento.Accion.CLASE_SUSPENDIDA).count() == 1
    cliente.enviar(reverse("clases:reactivar", kwargs={"pk": clase.pk}))
    clase.refresh_from_db()
    assert not clase.suspendida and clase.motivo_suspension == ""


def test_eliminar_sin_asistencia(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    clase = crear_clase(crear_taller(colegio_a, anio=anio))
    entrar(cliente, admin_a)
    cliente.enviar(reverse("clases:eliminar", kwargs={"pk": clase.pk}))
    assert not _clase_existe(clase)
    assert Evento.objects.filter(accion=Evento.Accion.CLASE_ELIMINADA, recurso_id=str(clase.pk)).exists()


def test_una_clase_con_asistencia_no_se_toca(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    clase = crear_clase(taller, fecha=hoy() - timedelta(days=1))
    registrar(clase, inscribir(taller, crear_estudiante(colegio_a)).estudiante)
    entrar(cliente, admin_a)
    suspender = cliente.enviar(
        reverse("clases:suspender", kwargs={"pk": clase.pk}), {"motivo": "otro"}, follow=True
    )
    assert "ya tiene asistencia registrada" in suspender.content.decode()
    datos = {"fecha": (hoy() + timedelta(days=1)).isoformat(), "inicio": "16:00", "fin": "17:00"}
    editar = cliente.enviar(reverse("clases:editar", kwargs={"pk": clase.pk}), datos)
    assert "ya tiene asistencia registrada" in editar.content.decode()
    cliente.enviar(reverse("clases:eliminar", kwargs={"pk": clase.pk}))
    clase.refresh_from_db()
    assert _clase_existe(clase) and not clase.suspendida and clase.fecha == hoy() - timedelta(days=1)


def test_anio_cerrado_es_de_solo_lectura(cliente, admin_a, colegio_a):
    cerrado = crear_anio(colegio_a, 2020, AnioEscolar.Estado.CERRADO)
    taller = crear_taller(colegio_a, anio=cerrado)
    clase = crear_clase(taller, fecha=cerrado.inicio + timedelta(days=2))
    entrar(cliente, admin_a)
    html = cliente.enviar(
        reverse("clases:suspender", kwargs={"pk": clase.pk}), {"motivo": "otro"}, follow=True
    ).content.decode()
    assert "está cerrado" in html
    datos = {"fecha": cerrado.inicio.isoformat(), "inicio": "10:00", "fin": "11:00"}
    cliente.enviar(reverse("clases:nueva", kwargs={"pk": taller.pk}), datos)
    cliente.enviar(reverse("clases:eliminar", kwargs={"pk": clase.pk}))
    clase.refresh_from_db()
    assert not clase.suspendida and _clase_existe(clase)
    with en_colegio(colegio_a):
        assert Clase.objects.count() == 1
    assert "Gestionar" in cliente.get(reverse("clases:taller", kwargs={"pk": taller.pk})).content.decode()
    detalle = cliente.get(reverse("clases:editar", kwargs={"pk": clase.pk})).content.decode()
    assert "Eliminar clase" not in detalle and "solo consulta" in detalle


def test_docente_no_gestiona_clases(cliente, docente_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    clase = crear_clase(crear_taller(colegio_a, anio=anio))
    entrar(cliente, docente_a)
    assert cliente.get(reverse("clases:taller", kwargs={"pk": clase.taller_id})).status_code == 403
    assert cliente.enviar(reverse("clases:eliminar", kwargs={"pk": clase.pk})).status_code == 403
    assert _clase_existe(clase)
