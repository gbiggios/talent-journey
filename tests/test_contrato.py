"""US1 · Aceptar el contrato de encargo (spec 009, FR-001)."""

import pytest
from django.urls import reverse

from talent.auditoria.models import Evento
from talent.colegios import contrato
from talent.colegios.models import Colegio

from .conftest import ADMIN, DOCENTE, crear_usuario, entrar


@pytest.fixture
def nuevo(db):
    """Un colegio recién creado: su administradora y un docente, sin contrato aceptado."""
    colegio = Colegio.objects.create(nombre="Colegio Nuevo")
    admin = crear_usuario("admin.nuevo@ejemplo.cl", "Admin Nuevo", (colegio, ADMIN))
    docente = crear_usuario("docente.nuevo@ejemplo.cl", "Docente Nuevo", (colegio, DOCENTE))
    return colegio, admin, docente


def test_sin_contrato_todo_lleva_al_contrato(cliente, nuevo):
    _, admin, _ = nuevo
    entrar(cliente, admin)
    for ruta in ("colegios:panel", "estudiantes:lista", "reportes:general", "privacidad:inicio"):
        respuesta = cliente.get(reverse(ruta))
        assert respuesta.status_code == 302 and respuesta["Location"] == reverse("colegios:contrato")
    assert (
        cliente.get(reverse("cuentas:cuenta")).status_code == 200
    )  # la cuenta propia no depende del contrato


def test_la_administradora_acepta(cliente, nuevo):
    colegio, admin, _ = nuevo
    entrar(cliente, admin)
    html = cliente.get(reverse("colegios:contrato")).content.decode()
    assert "Borrador pendiente de revisión legal" in html and 'name="acepto"' in html
    respuesta = cliente.enviar(reverse("colegios:contrato"), {})
    assert "Marca la casilla" in respuesta.content.decode()
    respuesta = cliente.enviar(reverse("colegios:contrato"), {"acepto": "on"})
    assert respuesta["Location"] == reverse("colegios:panel")
    colegio.refresh_from_db()
    assert colegio.contrato_version == contrato.CONTRATO_VERSION and colegio.contrato_aceptado_por == admin
    evento = Evento.objects.get(accion=Evento.Accion.CONTRATO_ACEPTADO)
    assert evento.detalle == {"version": contrato.CONTRATO_VERSION} and evento.ip == "127.0.0.1"
    assert cliente.get(reverse("estudiantes:lista")).status_code == 200


def test_el_docente_no_puede_aceptar(cliente, nuevo):
    colegio, _, docente = nuevo
    entrar(cliente, docente)
    assert cliente.get(reverse("mis_talleres:lista"))["Location"] == reverse("colegios:contrato")
    html = cliente.get(reverse("colegios:contrato")).content.decode()
    assert 'data-prueba="contrato-pendiente"' in html and 'name="acepto"' not in html
    assert cliente.enviar(reverse("colegios:contrato"), {"acepto": "on"}).status_code == 403
    colegio.refresh_from_db()
    assert colegio.contrato_version == ""


def test_una_version_nueva_obliga_a_aceptar_de_nuevo(cliente, admin_a, monkeypatch):
    entrar(cliente, admin_a)
    assert cliente.get(reverse("colegios:panel")).status_code == 200
    monkeypatch.setattr(contrato, "CONTRATO_VERSION", "2027-01")
    assert cliente.get(reverse("colegios:panel"))["Location"] == reverse("colegios:contrato")
