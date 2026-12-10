"""US2 · Nadie alcanza datos de otro colegio (constitución, principio I; plan §4)."""

from pathlib import Path

import pytest
from django.apps import apps
from django.urls import URLResolver, get_resolver, reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import Sala
from talent.colegios.contexto import (
    AccesoEntreColegios,
    ColegioNoDefinido,
    colegio_actual,
    en_colegio,
    plataforma,
)
from talent.colegios.models import ColegioManager, ColegioModel

from .conftest import crear_sala, entrar
from .rutas_con_id import APPS_DE_COLEGIO, MODELOS_DE_COLEGIO_SUELTOS, RUTAS_CON_ID

RAIZ = Path(__file__).resolve().parent.parent

# --- El manager falla cerrado -------------------------------------------------------------------------------


@pytest.mark.django_db
def test_consultar_sin_colegio_en_contexto_falla():
    with pytest.raises(ColegioNoDefinido):
        list(Sala.objects.all())


@pytest.mark.django_db
def test_crear_sin_colegio_en_contexto_falla():
    with pytest.raises(ColegioNoDefinido):
        Sala.objects.create(nombre="Sin colegio")


def test_el_contexto_solo_ve_su_colegio(colegio_a, colegio_b):
    crear_sala(colegio_a, "Gimnasio A")
    crear_sala(colegio_b, "Gimnasio B")
    with en_colegio(colegio_a):
        assert [s.nombre for s in Sala.objects.all()] == ["Gimnasio A"]
    with en_colegio(colegio_b):
        assert [s.nombre for s in Sala.objects.all()] == ["Gimnasio B"]


def test_no_se_puede_guardar_ni_borrar_un_objeto_de_otro_colegio(sala_a, colegio_b):
    with en_colegio(colegio_b):
        sala_a.nombre = "Robada"
        with pytest.raises(AccesoEntreColegios):
            sala_a.save()
        with pytest.raises(AccesoEntreColegios):
            sala_a.delete()


def test_el_contexto_se_limpia_despues_de_cada_peticion(cliente, admin_a):
    entrar(cliente, admin_a)
    assert cliente.get(reverse("salas:lista")).status_code == 200
    assert colegio_actual() is None


# --- Contrato: toda entidad de colegio está protegida -------------------------------------------------------


def test_todo_modelo_de_colegio_hereda_colegiomodel():
    modelos = [m for etiqueta in APPS_DE_COLEGIO for m in apps.get_app_config(etiqueta).get_models()]
    for modelo in modelos + MODELOS_DE_COLEGIO_SUELTOS:
        assert issubclass(modelo, ColegioModel), f"{modelo.__name__} no hereda ColegioModel"
        assert isinstance(modelo._default_manager, ColegioManager), f"{modelo.__name__} sin ColegioManager"


def test_sin_aislamiento_solo_se_usa_en_modulos_permitidos():
    permitidos = {
        RAIZ / "talent" / "colegios" / "contexto.py",  # define plataforma() (spec 010)
        RAIZ / "talent" / "colegios" / "models.py",
        RAIZ / "talent" / "colegios" / "permisos.py",
        RAIZ / "talent" / "colegios" / "admin.py",  # conteos del panel de plataforma (spec 009)
        RAIZ / "talent" / "cuentas" / "invitaciones.py",  # aceptar: aún no hay colegio activo (spec 002, R5)
    }
    infractores = [
        str(archivo.relative_to(RAIZ))
        for archivo in (RAIZ / "talent").rglob("*.py")
        if "migrations" not in archivo.parts
        and archivo not in permitidos
        and any(marca in archivo.read_text(encoding="utf-8") for marca in ("sin_aislamiento", "plataforma()"))
    ]
    assert infractores == []


def _rutas_con_uuid(patrones, espacio=""):
    for patron in patrones:
        if isinstance(patron, URLResolver):
            if patron.namespace == "admin":
                continue  # el panel de plataforma no usa datos de colegio (las salas no están registradas)
            prefijo = f"{espacio}{patron.namespace}:" if patron.namespace else espacio
            yield from _rutas_con_uuid(patron.url_patterns, prefijo)
        elif any(type(c).__name__ == "UUIDConverter" for c in patron.pattern.converters.values()):
            yield f"{espacio}{patron.name}"


def test_toda_ruta_con_uuid_esta_en_la_matriz():
    assert set(_rutas_con_uuid(get_resolver().url_patterns)) == set(RUTAS_CON_ID)


# --- Matriz: un usuario del colegio B no alcanza nada del colegio A -----------------------------------------

CASOS = [(ruta, metodo) for ruta, (_, metodos) in RUTAS_CON_ID.items() for metodo in metodos]


@pytest.mark.parametrize(("ruta", "metodo"), CASOS)
def test_matriz_otro_colegio_responde_404_y_no_cambia_nada(cliente, colegio_a, admin_b, ruta, metodo):
    fabrica, _ = RUTAS_CON_ID[ruta]
    objeto = fabrica(colegio_a)
    modelo = type(objeto)
    with plataforma():
        antes = modelo._base_manager.filter(pk=objeto.pk).values().get()

    entrar(cliente, admin_b)
    url = reverse(ruta, kwargs={"pk": objeto.pk})
    respuesta = cliente.get(url) if metodo == "GET" else cliente.enviar(url, {"nombre": "Robada"})

    assert respuesta.status_code == 404
    assert "No encontramos" in respuesta.content.decode()
    with plataforma():
        assert modelo._base_manager.filter(pk=objeto.pk).values().get() == antes
    assert Evento.objects.filter(
        accion=Evento.Accion.ACCESO_OTRO_COLEGIO_DENEGADO, recurso_id=str(objeto.pk), actor=admin_b
    ).exists()


def test_recurso_inexistente_responde_igual_que_uno_ajeno(cliente, admin_b):
    entrar(cliente, admin_b)
    respuesta = cliente.get(reverse("salas:editar", kwargs={"pk": "00000000-0000-4000-8000-000000000000"}))
    assert respuesta.status_code == 404
    assert not Evento.objects.filter(accion=Evento.Accion.ACCESO_OTRO_COLEGIO_DENEGADO).exists()


def test_los_identificadores_no_son_correlativos(colegio_a):
    a = crear_sala(colegio_a, "Uno")
    b = crear_sala(colegio_a, "Dos")
    assert a.pk.version == 4 and b.pk.version == 4
