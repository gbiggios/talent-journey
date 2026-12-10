"""US6 · Eliminación de los datos de un colegio (spec 008, FR-012 y FR-013)."""

import io
from datetime import date

import pytest
from axes.models import AccessAttempt
from django.core.management import call_command
from django.core.management.base import CommandError

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import Estudiante
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Colegio, Membresia
from talent.cuentas.models import DispositivoTOTP
from talent.privacidad.services.eliminacion import ORDEN

from .conftest import ADMIN, DOCENTE, activar_mfa, crear_usuario
from .fabricas import (
    clase_completa,
    crear_bitacora,
    crear_estudiante,
    crear_periodo,
    crear_planificacion,
    inscribir,
    registrar,
)


def _poblar(colegio):
    clase = clase_completa(colegio)
    estudiante = crear_estudiante(colegio, nombres="Martina", rut="12345678-5")
    inscribir(clase.taller, estudiante)
    registrar(clase, estudiante, presente=False, nota="Nota")
    crear_bitacora(clase)
    crear_planificacion(clase.taller)
    crear_periodo(clase.taller.anio, date(2026, 5, 21))
    return clase


def _conteo(colegio):
    with en_colegio(colegio):
        return {m.__name__: m.objects.count() for m in ORDEN}


@pytest.fixture
def escenario(colegio_a, colegio_b, admin_a, multi):
    _poblar(colegio_a)
    _poblar(colegio_b)
    activar_mfa(admin_a)
    AccessAttempt.objects.create(
        username="admin.a@ejemplo.cl", ip_address="127.0.0.1", failures_since_start=1
    )
    operador = crear_usuario("operador@ejemplo.cl", "Operador", (colegio_a, ADMIN), is_staff=True)
    Colegio.objects.filter(pk=colegio_a.pk).update(estado=Colegio.Estado.SUSPENDIDO)
    colegio_a.refresh_from_db()
    return {"operador": operador}


def eliminar(colegio, *extra):
    salida = io.StringIO()
    call_command("eliminar_colegio", str(colegio.pk), "--confirmar", colegio.nombre, *extra, stdout=salida)
    return salida.getvalue()


def test_rechaza_un_colegio_activo_y_la_confirmacion_mal_escrita(colegio_a, colegio_b, escenario):
    with pytest.raises(CommandError, match="Primero suspende"):
        eliminar(colegio_b, "--sin-exporte", "--aplicar")
    with pytest.raises(CommandError, match="nombre exacto"):
        call_command("eliminar_colegio", str(colegio_a.pk), "--confirmar", "colegio a", "--sin-exporte")


def test_exige_el_exporte_completo_previo(colegio_a, escenario):
    with pytest.raises(CommandError, match="nunca descargó su exporte completo"):
        eliminar(colegio_a, "--aplicar")
    registrar_evento(Evento.Accion.EXPORTE_COMPLETO, colegio=colegio_a)
    assert "Prueba sobre Colegio A" in eliminar(colegio_a)


def test_la_prueba_no_borra_nada(colegio_a, escenario):
    antes = _conteo(colegio_a)
    salida = eliminar(colegio_a, "--sin-exporte")
    assert "     1  estudiantes" in salida and "No se guardó nada" in salida
    assert _conteo(colegio_a) == antes
    colegio_a.refresh_from_db()
    assert colegio_a.estado == Colegio.Estado.SUSPENDIDO


def test_elimina_todo_y_emite_la_constancia(colegio_a, colegio_b, admin_a, multi, escenario, tmp_path):
    otro_antes = _conteo(colegio_b)
    registrar_evento(Evento.Accion.EXPORTE_COMPLETO, colegio=colegio_a)
    ruta = tmp_path / "constancia.txt"
    salida = eliminar(colegio_a, "--constancia", str(ruta), "--operador", "Giovanni", "--aplicar")

    assert set(_conteo(colegio_a).values()) == {0}
    assert _conteo(colegio_b) == otro_antes
    assert not Membresia.objects.filter(colegio=colegio_a).exists()
    colegio_a.refresh_from_db()
    assert colegio_a.estado == Colegio.Estado.ELIMINADO and colegio_a.eliminado_en is not None

    admin_a.refresh_from_db()
    assert admin_a.email == f"eliminada-{admin_a.pk}@cuentas.invalid" and admin_a.nombre == "Cuenta eliminada"
    assert not admin_a.is_active and not admin_a.has_usable_password()
    assert not DispositivoTOTP.objects.filter(usuario=admin_a).exists()
    assert not AccessAttempt.objects.filter(username="admin.a@ejemplo.cl").exists()
    multi.refresh_from_db()
    assert (
        multi.email == "multi@ejemplo.cl"
        and Membresia.objects.filter(usuario=multi, colegio=colegio_b).exists()
    )
    escenario["operador"].refresh_from_db()
    assert escenario["operador"].email == "operador@ejemplo.cl"

    evento = Evento.objects.get(accion=Evento.Accion.COLEGIO_ELIMINADO)
    assert evento.colegio == colegio_a and evento.detalle["estudiantes"] == 1
    assert evento.detalle["cuentas anonimizadas"] == 2  # admin_a y el docente del taller de la fábrica
    assert Evento.objects.filter(colegio=colegio_a).count() > 1  # la auditoría se conserva
    constancia = ruta.read_text(encoding="utf-8")
    assert constancia.startswith("CONSTANCIA DE ELIMINACIÓN DE DATOS") and "Operador: Giovanni" in constancia
    assert "  - estudiantes: 1" in constancia and constancia in salida
    with en_colegio(colegio_b):
        assert Estudiante.objects.filter(nombres="Martina").exists()

    with pytest.raises(CommandError, match="ya fueron eliminados"):
        eliminar(colegio_a, "--sin-exporte", "--aplicar")


def test_un_docente_de_dos_colegios_conserva_su_cuenta(colegio_a, colegio_b, escenario):
    usuario = crear_usuario("doble@ejemplo.cl", "Doble", (colegio_a, DOCENTE), (colegio_b, DOCENTE))
    eliminar(colegio_a, "--sin-exporte", "--aplicar")
    usuario.refresh_from_db()
    assert usuario.is_active and list(
        Membresia.objects.filter(usuario=usuario).values_list("colegio", flat=True)
    ) == [colegio_b.pk]
