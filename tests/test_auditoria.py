"""US4 · Operar la plataforma y auditar (FR-015–FR-019)."""

import pytest
from django.conf import settings
from django.contrib import admin
from django.db import DatabaseError, connection, transaction
from django.urls import reverse

from talent.auditoria.models import Evento, EventoInmutable
from talent.catalogos.models import Sala
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Colegio

from .conftest import entrar

PANEL = f"/{settings.ADMIN_URL}/"


@pytest.fixture
def evento(colegio_a):
    return Evento.objects.create(accion=Evento.Accion.SALA_CREADA, colegio=colegio_a, recurso_tipo="sala")


def test_evento_no_se_puede_modificar_ni_borrar_desde_la_app(evento):
    evento.resultado = Evento.Resultado.ERROR
    with pytest.raises(EventoInmutable):
        evento.save()
    with pytest.raises(EventoInmutable):
        evento.delete()
    with pytest.raises(EventoInmutable):
        Evento.objects.all().update(resultado="error")
    with pytest.raises(EventoInmutable):
        Evento.objects.all().delete()


@pytest.mark.parametrize(
    "sql", ["UPDATE auditoria_evento SET resultado = 'error'", "DELETE FROM auditoria_evento"]
)
def test_la_base_de_datos_rechaza_modificar_eventos(evento, sql):
    with pytest.raises(DatabaseError, match="inmutables"), transaction.atomic(), connection.cursor() as cur:
        cur.execute(sql)
    assert Evento.objects.filter(pk=evento.pk, resultado=Evento.Resultado.OK).exists()


def test_evento_trae_todos_los_campos(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    cliente.enviar(reverse("salas:nueva"), {"nombre": "Taller"})
    evento = Evento.objects.get(accion=Evento.Accion.SALA_CREADA)
    with en_colegio(colegio_a):
        sala = Sala.objects.get()
    assert evento.actor == admin_a
    assert evento.colegio == colegio_a
    assert evento.recurso_tipo == "sala" and evento.recurso_id == str(sala.pk)
    assert evento.ip == "127.0.0.1"
    assert evento.resultado == Evento.Resultado.OK
    assert evento.fecha is not None
    assert "Taller" not in str(evento.detalle)  # sin datos del recurso, solo su identificador


def test_el_panel_de_plataforma_es_solo_para_el_operador(cliente, otro_cliente, admin_a, operador):
    entrar(cliente, admin_a)
    respuesta = cliente.get(PANEL)
    assert respuesta.status_code == 302 and "login" in respuesta.url

    entrar(otro_cliente, operador)
    assert otro_cliente.get(PANEL).status_code == 200


def test_la_ruta_del_panel_no_es_la_predeterminada():
    assert settings.ADMIN_URL not in ("admin", "")


def test_la_auditoria_es_de_solo_lectura_en_el_panel(rf, operador):
    request = rf.get("/")
    request.user = operador
    modelo_admin = admin.site._registry[Evento]
    assert not modelo_admin.has_add_permission(request)
    assert not modelo_admin.has_change_permission(request)
    assert not modelo_admin.has_delete_permission(request)


def test_las_salas_no_se_ven_en_el_panel_de_plataforma():
    assert Sala not in admin.site._registry  # el operador no navega datos de colegios (plan §8)


def test_los_cambios_del_operador_quedan_auditados(otro_cliente, operador):
    colegio = Colegio.objects.create(nombre="Colegio Nuevo")
    entrar(otro_cliente, operador)
    url = reverse("admin:colegios_colegio_change", args=[colegio.pk])
    datos = {
        "nombre": "Colegio Nuevo",
        "estado": Colegio.Estado.SUSPENDIDO,
        "plan": Colegio.Plan.PILOTO,
        "limite_estudiantes": 1000,
        "limite_talleres": 50,
        "membresias-TOTAL_FORMS": 0,
        "membresias-INITIAL_FORMS": 0,
        "membresias-MIN_NUM_FORMS": 0,
        "membresias-MAX_NUM_FORMS": 1000,
    }
    respuesta = otro_cliente.enviar(url, datos)
    assert respuesta.status_code == 302, respuesta.content.decode()[:500]
    colegio.refresh_from_db()
    assert colegio.estado == Colegio.Estado.SUSPENDIDO
    evento = Evento.objects.get(accion=Evento.Accion.PLATAFORMA_COLEGIO_CAMBIADO)
    assert evento.actor == operador and evento.colegio == colegio
    assert evento.detalle["campos"] == ["estado"]
    datos["estado"] = Colegio.Estado.ELIMINADO  # solo el comando eliminar_colegio (spec 008)
    assert otro_cliente.enviar(url, datos).status_code == 200
    colegio.refresh_from_db()
    assert colegio.estado == Colegio.Estado.SUSPENDIDO
