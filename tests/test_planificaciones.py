"""US1 · Planificar el mes (FR-001–FR-003, FR-006, FR-010–FR-013)."""

from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import AnioEscolar
from talent.clases.models import Planificacion
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia

from .conftest import entrar
from .fabricas import TEXTOS, crear_anio, crear_estudiante, crear_planificacion, crear_taller, inscribir

Estado = Planificacion.Estado


def _taller_de(usuario, colegio, anio=None):
    anio = anio or crear_anio(colegio)
    return crear_taller(colegio, anio=anio, docente=Membresia.objects.get(usuario=usuario, colegio=colegio))


def _planes(taller):
    with en_colegio(taller.colegio):
        return {p.mes: p for p in Planificacion.objects.filter(taller=taller)}


def _nueva(cliente, taller, mes, **campos):
    datos = {"mes": mes, **TEXTOS, **campos}
    return cliente.enviar(reverse("planificaciones:nueva", kwargs={"pk": taller.pk}), datos, follow=True)


def test_crear_borrador_en_un_mes_libre(cliente, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a)
    entrar(cliente, docente_a)
    formulario = cliente.get(reverse("planificaciones:nueva", kwargs={"pk": taller.pk})).content.decode()
    assert '<option value="3"' in formulario and '<option value="12"' in formulario
    assert '<option value="1"' not in formulario  # enero no es del año escolar (marzo a diciembre)
    assert "No identifiques a estudiantes" in formulario
    html = _nueva(cliente, taller, 4).content.decode()
    assert "Planificación de abril guardada como borrador." in html
    assert _planes(taller)[4].estado == Estado.BORRADOR
    otra = cliente.get(reverse("planificaciones:nueva", kwargs={"pk": taller.pk})).content.decode()
    assert '<option value="4"' not in otra  # abril ya está ocupado
    assert Evento.objects.get(accion=Evento.Accion.PLANIFICACION_CREADA).detalle == {"mes": 4}


def test_mes_ocupado_o_fuera_del_anio_se_rechaza(cliente, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a)
    crear_planificacion(taller, mes=4)
    entrar(cliente, docente_a)
    _nueva(cliente, taller, 4)
    _nueva(cliente, taller, 1)
    assert set(_planes(taller)) == {4}


def test_editar_y_eliminar_el_borrador(cliente, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a)
    plan = crear_planificacion(taller, mes=5, recursos="")
    entrar(cliente, docente_a)
    datos = {**TEXTOS, "recursos": "Partituras y atriles"}
    cliente.enviar(reverse("planificaciones:editar", kwargs={"pk": plan.pk}), datos)
    plan.refresh_from_db()
    assert plan.recursos == "Partituras y atriles"
    assert Evento.objects.get(accion=Evento.Accion.PLANIFICACION_EDITADA).detalle == {"campos": ["recursos"]}
    cliente.enviar(reverse("planificaciones:eliminar", kwargs={"pk": plan.pk}))
    assert _planes(taller) == {}


def test_enviar_exige_los_tres_campos(cliente, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a)
    incompleta = crear_planificacion(taller, mes=5, recursos="", actividades="  ")
    entrar(cliente, docente_a)
    html = cliente.enviar(
        reverse("planificaciones:enviar", kwargs={"pk": incompleta.pk}), follow=True
    ).content.decode()
    assert "completa: recursos, actividades." in html
    incompleta.refresh_from_db()
    assert incompleta.estado == Estado.BORRADOR
    completa = crear_planificacion(taller, mes=6)
    cliente.enviar(reverse("planificaciones:enviar", kwargs={"pk": completa.pk}))
    completa.refresh_from_db()
    assert completa.estado == Estado.ENVIADA


def test_enviada_no_se_edita_ni_se_elimina(cliente, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a)
    plan = crear_planificacion(taller, mes=5, estado=Estado.ENVIADA)
    entrar(cliente, docente_a)
    cliente.enviar(reverse("planificaciones:editar", kwargs={"pk": plan.pk}), {**TEXTOS, "recursos": "Otro"})
    html = cliente.enviar(
        reverse("planificaciones:eliminar", kwargs={"pk": plan.pk}), follow=True
    ).content.decode()
    assert "Solo se puede eliminar un borrador." in html
    plan.refresh_from_db()
    assert plan.recursos == TEXTOS["recursos"] and plan.estado == Estado.ENVIADA
    detalle = cliente.get(reverse("planificaciones:detalle", kwargs={"pk": plan.pk})).content.decode()
    assert "Editar" not in detalle and "Eliminar borrador" not in detalle


def test_texto_con_nombre_de_inscrito_o_rut_se_rechaza(cliente, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a)
    inscribir(taller, crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto"))
    entrar(cliente, docente_a)
    html = _nueva(cliente, taller, 4, actividades="Martina Soto dirige el ensayo").content.decode()
    assert "El texto nombra a Martina Soto" in html and "(M. S.)" in html
    html = _nueva(cliente, taller, 4, recursos="Ficha del 12.345.678-5").content.decode()
    assert "incluye un RUT" in html
    assert _planes(taller) == {}


def test_docente_ajeno_no_ve_la_planificacion(cliente, docente_a, colegio_a):
    anio = crear_anio(colegio_a)
    ajena = crear_planificacion(crear_taller(colegio_a, anio=anio))
    entrar(cliente, docente_a)
    assert cliente.get(reverse("planificaciones:detalle", kwargs={"pk": ajena.pk})).status_code == 404
    assert cliente.get(reverse("planificaciones:taller", kwargs={"pk": ajena.taller_id})).status_code == 404
    assert Evento.objects.filter(
        accion=Evento.Accion.ACCESO_ROL_DENEGADO, recurso_id=str(ajena.taller_id)
    ).exists()


def test_anio_cerrado_de_solo_lectura(cliente, docente_a, colegio_a):
    cerrado = crear_anio(colegio_a, 2020, AnioEscolar.Estado.CERRADO)
    taller = _taller_de(docente_a, colegio_a, anio=cerrado)
    plan = crear_planificacion(taller, mes=5)
    entrar(cliente, docente_a)
    assert "está cerrado" in _nueva(cliente, taller, 6).content.decode()
    html = cliente.enviar(
        reverse("planificaciones:enviar", kwargs={"pk": plan.pk}), follow=True
    ).content.decode()
    assert "está cerrado" in html
    plan.refresh_from_db()
    assert plan.estado == Estado.BORRADOR and set(_planes(taller)) == {5}
