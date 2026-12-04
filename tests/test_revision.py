"""US2 · Revisar las planificaciones (FR-004, FR-005)."""

from types import SimpleNamespace

import pytest
from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.services.talleres import Rechazo
from talent.clases.models import Planificacion
from talent.clases.services.planificaciones import devolver
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia

from .conftest import entrar
from .fabricas import TEXTOS, crear_anio, crear_planificacion, crear_taller

Estado = Planificacion.Estado
OBSERVACION = "Falta detallar los recursos"


def _taller_de(usuario, colegio, nombre=None):
    anio = crear_anio(colegio)
    return crear_taller(
        colegio, anio=anio, nombre=nombre, docente=Membresia.objects.get(usuario=usuario, colegio=colegio)
    )


def _devolver(cliente, plan, observacion=OBSERVACION):
    url = reverse("planificaciones:devolver", kwargs={"pk": plan.pk})
    return cliente.enviar(url, {"observacion": observacion}, follow=True).content.decode()


def test_grilla_con_estados_y_por_revisar(cliente, admin_a, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a, nombre="Orquesta")
    crear_planificacion(taller, mes=3, estado=Estado.APROBADA)
    enviada = crear_planificacion(taller, mes=4, estado=Estado.ENVIADA)
    crear_planificacion(taller, mes=5)
    entrar(cliente, admin_a)
    html = cliente.get(reverse("planificaciones:grilla")).content.decode()
    assert "Por revisar (1)" in html and reverse("planificaciones:detalle", kwargs={"pk": enviada.pk}) in html
    for estado in ("Aprobada", "Enviada a revisión", "Borrador"):
        assert estado in html
    assert "Orquesta" in html and "Dic" in html


def test_aprobar_solo_una_enviada(cliente, admin_a, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a)
    borrador = crear_planificacion(taller, mes=4)
    enviada = crear_planificacion(taller, mes=5, estado=Estado.ENVIADA)
    entrar(cliente, admin_a)
    html = cliente.enviar(reverse("planificaciones:aprobar", kwargs={"pk": borrador.pk}), follow=True)
    assert "Solo se puede aprobar una planificación enviada" in html.content.decode()
    cliente.enviar(reverse("planificaciones:aprobar", kwargs={"pk": enviada.pk}))
    borrador.refresh_from_db()
    enviada.refresh_from_db()
    assert borrador.estado == Estado.BORRADOR
    assert enviada.estado == Estado.APROBADA and enviada.revisada_por == admin_a and enviada.revisada_en


def test_devolver_corregir_reenviar_y_aprobar(cliente, otro_cliente, admin_a, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a)
    plan = crear_planificacion(taller, mes=4, estado=Estado.ENVIADA)
    entrar(cliente, admin_a)
    assert "Escribe la observación" in _devolver(cliente, plan, "   ")
    plan.refresh_from_db()
    assert plan.estado == Estado.ENVIADA
    _devolver(cliente, plan)
    plan.refresh_from_db()
    assert plan.estado == Estado.OBSERVADA and plan.observacion == OBSERVACION

    entrar(otro_cliente, docente_a)
    assert (
        OBSERVACION
        in otro_cliente.get(reverse("planificaciones:detalle", kwargs={"pk": plan.pk})).content.decode()
    )
    datos = {**TEXTOS, "recursos": "Partituras, atriles y metrónomo"}
    otro_cliente.enviar(reverse("planificaciones:editar", kwargs={"pk": plan.pk}), datos)
    otro_cliente.enviar(reverse("planificaciones:enviar", kwargs={"pk": plan.pk}))
    plan.refresh_from_db()
    assert plan.estado == Estado.ENVIADA and plan.recursos.startswith("Partituras")

    cliente.enviar(reverse("planificaciones:aprobar", kwargs={"pk": plan.pk}))
    plan.refresh_from_db()
    assert plan.estado == Estado.APROBADA


def test_devolver_una_aprobada(cliente, admin_a, docente_a, colegio_a):
    plan = crear_planificacion(_taller_de(docente_a, colegio_a), estado=Estado.APROBADA)
    entrar(cliente, admin_a)
    _devolver(cliente, plan, "Cambió el calendario de mayo")
    plan.refresh_from_db()
    assert plan.estado == Estado.OBSERVADA and plan.editable


def test_el_docente_no_aprueba_ni_devuelve(cliente, docente_a, colegio_a):
    plan = crear_planificacion(_taller_de(docente_a, colegio_a), estado=Estado.ENVIADA)
    entrar(cliente, docente_a)
    assert cliente.enviar(reverse("planificaciones:aprobar", kwargs={"pk": plan.pk})).status_code == 403
    url = reverse("planificaciones:devolver", kwargs={"pk": plan.pk})
    assert cliente.enviar(url, {"observacion": "x"}).status_code == 403
    assert cliente.get(reverse("planificaciones:grilla")).status_code == 403
    plan.refresh_from_db()
    assert plan.estado == Estado.ENVIADA


def test_auditoria_sin_el_texto_de_la_observacion(cliente, admin_a, docente_a, colegio_a):
    plan = crear_planificacion(_taller_de(docente_a, colegio_a), mes=7, estado=Estado.ENVIADA)
    entrar(cliente, admin_a)
    _devolver(cliente, plan)
    evento = Evento.objects.get(accion=Evento.Accion.PLANIFICACION_DEVUELTA)
    assert evento.detalle == {"mes": 7} and OBSERVACION not in str(evento.detalle)


def test_el_servicio_tambien_exige_la_observacion(admin_a, docente_a, colegio_a):
    """El formulario ya la exige; el servicio no confía en eso (otros llamadores, p. ej. una API futura)."""
    plan = crear_planificacion(_taller_de(docente_a, colegio_a), estado=Estado.ENVIADA)
    with en_colegio(colegio_a), pytest.raises(Rechazo, match="Escribe la observación"):
        devolver(SimpleNamespace(user=admin_a), plan, "   ")
    plan.refresh_from_db()
    assert plan.estado == Estado.ENVIADA
