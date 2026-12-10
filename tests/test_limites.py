"""US3 · Planes y límites (spec 009, FR-005 y FR-006)."""

from datetime import date

import pytest
from django.urls import reverse

from talent.catalogos.models import AnioEscolar, Estudiante, Taller
from talent.catalogos.services import talleres as servicio_talleres
from talent.catalogos.services.limites import LimitePlan
from talent.colegios.contexto import en_colegio

from .conftest import crear_sala, entrar
from .fabricas import crear_anio, crear_estudiante, crear_taller, docente_de
from .test_carga import planilla, subir


def _limites(colegio, estudiantes=None, talleres=None):
    if estudiantes is not None:
        colegio.limite_estudiantes = estudiantes
    if talleres is not None:
        colegio.limite_talleres = talleres
    colegio.save()


def test_no_se_crea_ni_reactiva_sobre_el_limite(cliente, admin_a, colegio_a):
    _limites(colegio_a, estudiantes=2)
    crear_estudiante(colegio_a)
    inactivo = crear_estudiante(colegio_a)
    with en_colegio(colegio_a):
        Estudiante.objects.filter(pk=inactivo.pk).update(activo=False)
    entrar(cliente, admin_a)
    datos = {"nombres": "Ana", "apellidos": "Soto", "curso": "5°B", "rut": "", "correo": ""}
    assert cliente.enviar(reverse("estudiantes:nuevo"), datos).status_code == 302  # el inactivo no cuenta
    respuesta = cliente.enviar(reverse("estudiantes:nuevo"), {**datos, "nombres": "Luis"})
    assert "Tu plan permite 2 estudiantes activos" in respuesta.content.decode()
    respuesta = cliente.enviar(reverse("estudiantes:reactivar", kwargs={"pk": inactivo.pk}), follow=True)
    assert "Tu plan permite 2 estudiantes activos" in respuesta.content.decode()
    with en_colegio(colegio_a):
        assert Estudiante.objects.filter(activo=True).count() == 2


def test_la_carga_omite_lo_que_excede(cliente, admin_a, colegio_a):
    _limites(colegio_a, estudiantes=2)
    crear_estudiante(colegio_a)
    entrar(cliente, admin_a)
    respuesta = subir(
        cliente, planilla(["Ana", "Soto", "5°B"], ["Luis", "Rojas", "5°B"], ["Eva", "Díaz", "5°B"])
    )
    filas = respuesta.context["resultado"]["filas"]
    assert [f.accion for f in filas] == ["crear", "omitir", "omitir"]
    assert filas[1].motivo == "Se alcanzó el límite de estudiantes activos del plan."
    cliente.enviar(reverse("carga:confirmar"), {"token": respuesta.context["token"]})
    with en_colegio(colegio_a):
        assert Estudiante.objects.count() == 2


def test_talleres_crear_reactivar_y_copiar(colegio_a):
    _limites(colegio_a, talleres=1)
    anio = crear_anio(colegio_a, 2026)
    existente = crear_taller(colegio_a, anio=anio, nombre="Orquesta")
    with en_colegio(colegio_a):
        datos = {
            "nombre": "Coro",
            "objetivo": "x",
            "cupo": None,
            "sala": crear_sala(colegio_a, "Aula"),
            "docente": docente_de(colegio_a),
        }
        with pytest.raises(LimitePlan, match="1 talleres activos por año"):
            servicio_talleres.crear_taller(None, anio, datos)
        Taller.objects.filter(pk=existente.pk).update(activo=False)
        otro = servicio_talleres.crear_taller(None, anio, datos)
        with pytest.raises(LimitePlan):
            servicio_talleres.cambiar_estado_taller(None, Taller.objects.get(pk=existente.pk), True)
        Taller.objects.filter(pk=existente.pk).update(activo=True)
        destino = AnioEscolar.objects.create(
            anio=2027,
            inicio=date(2027, 3, 1),
            termino=date(2027, 12, 15),
            estado=AnioEscolar.Estado.PREPARACION,
        )
        resultado = servicio_talleres.copiar_talleres(None, anio, destino)
        assert len(resultado["copiados"]) == 1 and len(resultado["omitidos"]) == 1
        assert otro.activo


def test_el_uso_se_ve_en_la_configuracion(cliente, admin_a, colegio_a):
    _limites(colegio_a, estudiantes=500)
    crear_estudiante(colegio_a)
    entrar(cliente, admin_a)
    html = cliente.get(reverse("colegios:configuracion")).content.decode()
    assert "1 de 500" in html
