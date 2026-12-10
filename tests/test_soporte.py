"""US4 · Modo soporte auditado y actividad del colegio (spec 009, FR-007 a FR-009)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.colegios.models import AccesoSoporte, Colegio

from .conftest import entrar
from .fabricas import crear_estudiante

Accion = Evento.Accion


def iniciar(cliente, colegio, motivo="No ve los reportes de abril", minutos=30):
    url = reverse("admin:colegios_colegio_soporte", args=[colegio.pk])
    return cliente.enviar(url, {"motivo": motivo, "minutos": minutos})


@pytest.fixture
def soporte(cliente, operador, colegio_a):
    entrar(cliente, operador)
    respuesta = iniciar(cliente, colegio_a)
    assert respuesta["Location"] == reverse("colegios:panel")
    return cliente


def test_iniciar_y_navegar_en_solo_lectura(soporte, operador, colegio_a):
    crear_estudiante(colegio_a, nombres="Martina")
    acceso = AccesoSoporte.objects.get()
    assert (acceso.colegio, acceso.operador, acceso.motivo) == (
        colegio_a,
        operador,
        "No ve los reportes de abril",
    )
    assert acceso.fin - acceso.inicio == timedelta(minutes=30)
    assert Evento.objects.get(accion=Accion.SOPORTE_INICIADO).detalle == {"minutos": 30}

    html = soporte.get(reverse("estudiantes:lista")).content.decode()
    assert 'data-prueba="franja-soporte"' in html and "Martina" in html
    pagina = Evento.objects.filter(accion=Accion.SOPORTE_PAGINA, detalle__ruta="estudiantes:lista").get()
    assert pagina.colegio == colegio_a and pagina.actor == operador


def test_no_guarda_ni_descarga(soporte, colegio_a):
    respuesta = soporte.enviar(reverse("colegios:configuracion"), {"umbral_alerta": 50})
    assert respuesta.status_code == 403
    assert soporte.get(reverse("reportes:exportar_general")).status_code == 403
    colegio_a.refresh_from_db()
    assert colegio_a.umbral_alerta == 75
    rutas = [
        e.detalle["ruta"] for e in Evento.objects.filter(accion=Accion.SOPORTE_DENEGADO).order_by("fecha")
    ]
    assert rutas == ["colegios:configuracion", "reportes:exportar_general"]
    assert soporte.enviar(reverse("colegios:contrato"), {"acepto": "on"}).status_code == 403


def test_terminar_y_vencer(soporte, colegio_a):
    respuesta = soporte.enviar(reverse("colegios:terminar_soporte"))
    assert respuesta["Location"] == reverse("admin:index")
    assert AccesoSoporte.objects.get().cerrado_en is not None
    assert soporte.get(reverse("estudiantes:lista"))["Location"] == reverse("colegios:elegir")

    iniciar(soporte, colegio_a, minutos=5)
    nuevo = AccesoSoporte.objects.get(cerrado_en__isnull=True)
    AccesoSoporte.objects.filter(pk=nuevo.pk).update(
        inicio=timezone.now() - timedelta(minutes=10), fin=timezone.now() - timedelta(minutes=5)
    )
    assert soporte.get(reverse("estudiantes:lista"))["Location"] == reverse("colegios:elegir")
    assert AccesoSoporte.objects.get(pk=nuevo.pk).cerrado_en is not None
    assert Evento.objects.filter(accion=Accion.SOPORTE_TERMINADO, detalle__vencido=True).exists()


def test_un_soporte_nuevo_cierra_el_anterior(soporte, colegio_b):
    iniciar(soporte, colegio_b)
    assert AccesoSoporte.objects.filter(cerrado_en__isnull=True).get().colegio == colegio_b
    assert AccesoSoporte.objects.count() == 2


def test_solo_colegios_activos_y_solo_el_operador(cliente, otro_cliente, operador, admin_a, colegio_a):
    Colegio.objects.filter(pk=colegio_a.pk).update(estado=Colegio.Estado.SUSPENDIDO)
    entrar(cliente, operador)
    assert iniciar(cliente, colegio_a).status_code == 302
    assert not AccesoSoporte.objects.exists()
    Colegio.objects.filter(pk=colegio_a.pk).update(estado=Colegio.Estado.ACTIVO)
    entrar(otro_cliente, admin_a)
    assert iniciar(otro_cliente, colegio_a)["Location"].startswith(reverse("admin:login"))
    assert not AccesoSoporte.objects.exists()


def test_la_administradora_ve_la_actividad(soporte, otro_cliente, admin_a, docente_a):
    soporte.get(reverse("estudiantes:lista"))
    entrar(otro_cliente, admin_a)
    respuesta = otro_cliente.get(reverse("colegios:actividad"))
    html = respuesta.content.decode()
    assert "No ve los reportes de abril" in html and "Operador" in html
    filtrada = otro_cliente.get(reverse("colegios:actividad"), {"grupo": "soporte"}).context["pagina"]
    assert {e.accion for e in filtrada} == {Accion.SOPORTE_INICIADO, Accion.SOPORTE_PAGINA}
    entrar(otro_cliente, docente_a)
    assert otro_cliente.get(reverse("colegios:actividad")).status_code == 403
