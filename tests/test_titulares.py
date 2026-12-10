"""US1–US3 · Derechos sobre un estudiante: acceso, bloqueo y anonimización (spec 008, FR-001 a FR-006)."""

import io
import json
from datetime import date

import pytest
from django.db import connection
from django.urls import reverse
from openpyxl import load_workbook

from talent.auditoria.models import Evento
from talent.catalogos.models import Estudiante, Inscripcion
from talent.catalogos.services import talleres as servicio_talleres
from talent.catalogos.services.talleres import Rechazo
from talent.clases.services.asistencia import nomina
from talent.colegios.contexto import en_colegio, plataforma
from talent.colegios.models import Membresia
from talent.reportes.services import informe_taller, periodo_por_defecto

from .conftest import entrar
from .fabricas import (
    crear_anio,
    crear_bitacora,
    crear_clase,
    crear_estudiante,
    crear_planificacion,
    crear_taller,
    inscribir,
    registrar,
)
from .test_carga import planilla, subir

Accion = Evento.Accion


def _escenario(colegio, docente=None):
    """Martina Soto (con RUT y correo) en Orquesta 2025: una asistencia presente y una ausente con nota."""
    anio = crear_anio(colegio, 2025)
    taller = crear_taller(colegio, anio=anio, nombre="Orquesta", docente=docente)
    martina = crear_estudiante(
        colegio, nombres="Martina", apellidos="Soto Díaz", rut="12345678-5", correo="msoto@colegio.cl"
    )
    otro = crear_estudiante(colegio, nombres="Tomás", apellidos="Rojas")
    inscribir(taller, martina)
    inscribir(taller, otro)
    clase = crear_clase(taller, fecha=date(2025, 4, 7))
    registrar(clase, martina)
    registrar(clase, otro)
    otra = crear_clase(taller, fecha=date(2025, 4, 14))
    registrar(otra, martina, presente=False, nota="Control médico")
    registrar(otra, otro, presente=False)
    return taller, martina, clase


def _accion(cliente, ruta, estudiante, **datos):
    return cliente.enviar(reverse(f"privacidad:{ruta}", kwargs={"pk": estudiante.pk}), datos, follow=True)


def _recargar(estudiante):
    with en_colegio(estudiante.colegio):
        return Estudiante.objects.get(pk=estudiante.pk)


# --- US1: acceso y portabilidad ---------------------------------------------------------------------------


def test_datos_en_excel(cliente, admin_a, colegio_a):
    _, martina, _ = _escenario(colegio_a)
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("privacidad:datos", kwargs={"pk": martina.pk}))
    assert respuesta["Cache-Control"] == "no-store"
    assert "Martina" not in respuesta["Content-Disposition"]
    libro = load_workbook(io.BytesIO(respuesta.content))
    assert libro.sheetnames == ["Datos", "Talleres", "Asistencia", "Acerca de"]
    datos = {f[0].value: f[1].value for f in libro["Datos"].iter_rows(min_row=2)}
    assert (datos["Nombres"], datos["RUT"], datos["Correo institucional"]) == (
        "Martina",
        "12.345.678-5",
        "msoto@colegio.cl",
    )
    asistencia = [[c.value for c in f] for f in libro["Asistencia"].iter_rows(min_row=2)]
    assert asistencia == [
        ["07-04-2025", "Orquesta", "Presente", None, None, None],
        ["14-04-2025", "Orquesta", "Ausente", "Sin informar", "Control médico", None],
    ]
    evento = Evento.objects.get(accion=Accion.DATOS_TITULAR_EXPORTADOS)
    assert evento.detalle == {"formato": "xlsx", "inscripciones": 1, "asistencias": 2}
    assert evento.recurso_id == str(martina.pk)


def test_datos_en_json(cliente, admin_a, colegio_a):
    _, martina, _ = _escenario(colegio_a)
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("privacidad:datos", kwargs={"pk": martina.pk}), {"formato": "json"})
    datos = json.loads(respuesta.content)
    assert datos["estudiante"]["rut"] == "12.345.678-5"
    assert datos["inscripciones"][0]["taller"] == "Orquesta"
    assert datos["asistencias"][1]["nota"] == "Control médico"


def test_el_docente_no_alcanza_los_derechos(cliente, docente_a, colegio_a):
    _, martina, _ = _escenario(colegio_a)
    entrar(cliente, docente_a)
    assert cliente.get(reverse("privacidad:datos", kwargs={"pk": martina.pk})).status_code == 403
    for ruta in ("bloquear", "desbloquear", "anonimizar"):
        assert cliente.enviar(reverse(f"privacidad:{ruta}", kwargs={"pk": martina.pk})).status_code == 403
    assert cliente.get(reverse("privacidad:inicio")).status_code == 403


# --- US2: bloqueo -----------------------------------------------------------------------------------------


def test_bloquear_lo_saca_de_todo_y_desbloquear_lo_devuelve(
    cliente, otro_cliente, admin_a, docente_a, colegio_a
):
    membresia = Membresia.objects.get(usuario=docente_a)
    taller, martina, clase = _escenario(colegio_a, docente=membresia)
    entrar(cliente, admin_a)
    respuesta = _accion(cliente, "bloquear", martina, motivo="solicitud")
    assert "Datos bloqueados" in respuesta.content.decode()
    assert _recargar(martina).bloqueo_motivo == "solicitud"
    assert Evento.objects.get(accion=Accion.ESTUDIANTE_BLOQUEADO).detalle == {"motivo": "solicitud"}
    assert "Ya estaba bloqueado" in _accion(cliente, "bloquear", martina, motivo="otro").content.decode()

    with en_colegio(colegio_a):
        assert martina not in nomina(clase)
        informe = informe_taller(taller, periodo_por_defecto(taller.anio))
        assert {f["nombres"] for f in informe["filas"]} == {"Tomás"}
        Inscripcion.objects.filter(estudiante=martina).update(activa=False)
        assert martina not in servicio_talleres.candidatos(taller)
        with pytest.raises(Rechazo, match="bloqueados"):
            servicio_talleres.inscribir(None, taller, _recargar(martina))
        Inscripcion.objects.filter(estudiante=martina).update(activa=True)
    entrar(otro_cliente, docente_a)
    assert (
        "Soto Díaz"
        not in otro_cliente.get(reverse("mis_talleres:detalle", kwargs={"pk": taller.pk})).content.decode()
    )
    assert (
        "Martina"
        not in otro_cliente.get(reverse("clases:asistencia", kwargs={"pk": clase.pk})).content.decode()
    )
    (fila,) = subir(cliente, planilla(["Martina", "Soto Díaz", "6°A", "12.345.678-5", ""])).context[
        "resultado"
    ]["filas"]
    assert (fila.accion, fila.motivo) == ("omitir", "El estudiante tiene sus datos bloqueados.")

    _accion(cliente, "desbloquear", martina)
    assert not _recargar(martina).bloqueado
    with en_colegio(colegio_a):
        assert martina in nomina(clase)
    assert Evento.objects.filter(accion=Accion.ESTUDIANTE_DESBLOQUEADO).exists()


def test_bloqueado_se_puede_corregir(cliente, admin_a, colegio_a):
    _, martina, _ = _escenario(colegio_a)
    entrar(cliente, admin_a)
    _accion(cliente, "bloquear", martina, motivo="verificacion")
    cliente.enviar(
        reverse("estudiantes:editar", kwargs={"pk": martina.pk}),
        {"nombres": "Martina", "apellidos": "Soto Díaz", "curso": "6°A", "rut": "12.345.678-5", "correo": ""},
    )
    assert _recargar(martina).curso == "6°A"
    html = cliente.get(reverse("estudiantes:detalle", kwargs={"pk": martina.pk})).content.decode()
    assert "Bloqueado: datos en verificación" in html


# --- US3: anonimización -----------------------------------------------------------------------------------


def test_la_confirmacion_lista_las_menciones(cliente, admin_a, colegio_a):
    taller, martina, clase = _escenario(colegio_a)
    crear_bitacora(clase, texto="Martina Soto llegó tarde al ensayo")
    crear_bitacora(crear_clase(taller, fecha=date(2025, 4, 21)), texto="Ensayo sin novedades")
    crear_planificacion(taller, mes=5, actividades="Solo de MARTINA SOTO en la muestra")
    entrar(cliente, admin_a)
    html = cliente.get(reverse("privacidad:anonimizar", kwargs={"pk": martina.pk})).content.decode()
    assert "Bitácora de Orquesta, clase del 07-04-2025" in html
    assert "Planificación de Orquesta, mayo" in html
    assert "21-04-2025" not in html


def test_anonimizar_borra_la_identidad_y_conserva_los_porcentajes(cliente, admin_a, colegio_a):
    taller, martina, _ = _escenario(colegio_a)
    with en_colegio(colegio_a):
        antes = informe_taller(taller, periodo_por_defecto(taller.anio))["porcentaje"]
    entrar(cliente, admin_a)
    respuesta = _accion(cliente, "anonimizar", martina, confirmacion="anonimizar")
    assert "Escribe ANONIMIZAR" in respuesta.content.decode()
    assert not _recargar(martina).anonimizado

    respuesta = _accion(cliente, "anonimizar", martina, confirmacion="ANONIMIZAR")
    assert "1 inscripciones dadas de baja y 1 notas borradas" in respuesta.content.decode()
    with plataforma(), connection.cursor() as cursor:  # lectura cruda: RLS la limitaría al colegio activo
        cursor.execute(
            "SELECT nombres, apellidos, curso, rut, rut_indice, correo, activo "
            "FROM catalogos_estudiante WHERE id = %s",
            [martina.pk],
        )
        assert cursor.fetchone() == ("Estudiante", "anonimizado", "—", None, None, None, False)
        cursor.execute(
            "SELECT count(*) FROM clases_asistencia WHERE estudiante_id = %s AND nota IS NOT NULL",
            [martina.pk],
        )
        assert cursor.fetchone() == (0,)
    with en_colegio(colegio_a):
        assert not Inscripcion.objects.filter(estudiante=martina, activa=True).exists()
        assert informe_taller(taller, periodo_por_defecto(taller.anio))["porcentaje"] == antes
    evento = Evento.objects.get(accion=Accion.ESTUDIANTE_ANONIMIZADO)
    assert evento.detalle == {"inscripciones_dadas_de_baja": 1, "notas_borradas": 1}
    assert 'data-prueba="anonimizado"' in respuesta.content.decode()


def test_un_anonimizado_ya_no_se_trata(cliente, admin_a, colegio_a):
    _, martina, _ = _escenario(colegio_a)
    entrar(cliente, admin_a)
    _accion(cliente, "anonimizar", martina, confirmacion="ANONIMIZAR")
    assert (
        "no tiene datos que editar"
        in cliente.get(reverse("estudiantes:editar", kwargs={"pk": martina.pk}), follow=True).content.decode()
    )
    assert (
        "no se puede reactivar"
        in cliente.enviar(
            reverse("estudiantes:reactivar", kwargs={"pk": martina.pk}), follow=True
        ).content.decode()
    )
    assert "fue anonimizado" in _accion(cliente, "bloquear", martina, motivo="otro").content.decode()
    assert (
        "fue anonimizado"
        in cliente.get(reverse("privacidad:datos", kwargs={"pk": martina.pk}), follow=True).content.decode()
    )
    assert (
        "ya fue anonimizado"
        in cliente.get(
            reverse("privacidad:anonimizar", kwargs={"pk": martina.pk}), follow=True
        ).content.decode()
    )
    assert not _recargar(martina).activo and not _recargar(martina).bloqueado


def test_anonimizar_a_un_bloqueado(cliente, admin_a, colegio_a):
    _, martina, _ = _escenario(colegio_a)
    entrar(cliente, admin_a)
    _accion(cliente, "bloquear", martina, motivo="solicitud")
    _accion(cliente, "anonimizar", martina, confirmacion="ANONIMIZAR")
    estudiante = _recargar(martina)
    assert estudiante.anonimizado and not estudiante.bloqueado and estudiante.bloqueo_motivo == ""
