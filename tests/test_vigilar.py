"""US4 · Vigilancia y alertas (spec 010, FR-006)."""

import io

import pytest
from django.core import mail
from django.core.management import call_command

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento

A = Evento.Accion


@pytest.fixture(autouse=True)
def operador_en_admins(settings):
    settings.ADMINS = ["operador@ejemplo.cl"]


def vigilar():
    salida = io.StringIO()
    call_command("vigilar", stdout=salida)
    return salida.getvalue()


def _fallidos(n, ip):
    for _ in range(n):
        Evento.objects.create(accion=A.SESION_FALLIDA, ip=ip, resultado=Evento.Resultado.DENEGADO)


@pytest.mark.django_db
def test_sin_alertas_no_envia_correo():
    _fallidos(3, "10.0.0.5")
    assert "Sin alertas" in vigilar()
    assert mail.outbox == []


@pytest.mark.django_db
def test_rafaga_de_logins_fallidos():
    _fallidos(10, "10.0.0.5")
    _fallidos(9, "10.0.0.6")
    salida = vigilar()
    assert "Ráfaga de inicios de sesión fallidos: 10 desde 10.0.0.5." in salida and "10.0.0.6" not in salida
    (correo,) = mail.outbox
    assert correo.to == ["operador@ejemplo.cl"] and "1 alertas de seguridad" in correo.subject


def test_exportes_masivos_y_exporte_completo(admin_a, colegio_a):
    for _ in range(5):
        registrar_evento(A.EXPORTE_DESCARGADO, actor=admin_a, colegio=colegio_a)
    salida = vigilar()
    assert "Exportes masivos: 5 de admin.a@ejemplo.cl." in salida
    registrar_evento(A.EXPORTE_COMPLETO, actor=admin_a, colegio=colegio_a)
    assert "Exporte completo de un colegio en Colegio A (admin.a@ejemplo.cl" in vigilar()


def test_enumeracion_entre_colegios(admin_b):
    for _ in range(10):
        registrar_evento(A.ACCESO_OTRO_COLEGIO_DENEGADO, actor=admin_b, resultado=Evento.Resultado.DENEGADO)
    assert "Posible enumeración entre colegios: 10 accesos denegados de admin.b@ejemplo.cl." in vigilar()


def test_acciones_que_siempre_se_informan(operador, colegio_a):
    for accion in (A.SOPORTE_INICIADO, A.LLAVES_ROTADAS, A.CUENTA_BLOQUEADA):
        registrar_evento(accion, actor=operador, colegio=colegio_a)
    salida = vigilar()
    assert "Acceso de soporte iniciado en Colegio A (operador@ejemplo.cl" in salida
    assert "Llaves de cifrado rotadas" in salida and "Cuenta bloqueada por intentos" in salida


@pytest.mark.django_db
def test_los_bloqueos_repetidos_son_una_alerta():
    """Del simulacro: nueve bloqueos de la misma IP aparecían como nueve alertas."""
    for _ in range(9):
        Evento.objects.create(
            accion=A.CUENTA_BLOQUEADA, ip="10.51.79.139", resultado=Evento.Resultado.DENEGADO
        )
    salida = vigilar()
    assert salida.count("Cuenta bloqueada por intentos") == 1
    assert "Cuenta bloqueada por intentos (10.51.79.139): 9 veces, la última el" in salida


@pytest.mark.django_db
def test_solo_la_ventana_pedida():
    _fallidos(10, "10.0.0.5")
    # Los eventos son inmutables (no se pueden mover en el tiempo): una ventana de 0 minutos los deja fuera.
    salida = io.StringIO()
    call_command("vigilar", "--minutos", "0", stdout=salida)
    assert "Sin alertas" in salida.getvalue()
