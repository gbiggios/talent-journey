"""US3 · Bitácora de la clase (FR-007–FR-011)."""

from datetime import timedelta

from django.db import connection
from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import AnioEscolar
from talent.clases.models import Bitacora
from talent.colegios.contexto import en_colegio, plataforma
from talent.colegios.models import Membresia

from .conftest import entrar
from .fabricas import (
    crear_anio,
    crear_anio_en_curso,
    crear_bitacora,
    crear_clase,
    crear_estudiante,
    crear_taller,
    hoy,
    inscribir,
)

TEXTO = "Ensayo de la primera parte del repertorio"


def _taller_de(usuario, colegio, anio):
    return crear_taller(colegio, anio=anio, docente=Membresia.objects.get(usuario=usuario, colegio=colegio))


def _guardar(cliente, clase, texto):
    url = reverse("clases:bitacora", kwargs={"pk": clase.pk})
    return cliente.enviar(url, {"texto": texto}, follow=True).content.decode()


def _bitacora(clase):
    with en_colegio(clase.colegio):
        return Bitacora.objects.filter(clase=clase).first()


def test_guardar_editar_y_borrar(cliente, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a, crear_anio_en_curso(colegio_a))
    clase = crear_clase(taller, fecha=hoy() - timedelta(days=1))
    entrar(cliente, docente_a)
    pantalla = cliente.get(reverse("clases:asistencia", kwargs={"pk": clase.pk})).content.decode()
    assert "Bitácora de la clase" in pantalla and "No identifiques a estudiantes" in pantalla
    assert "Bitácora guardada." in _guardar(cliente, clase, TEXTO)
    assert _bitacora(clase).texto == TEXTO
    lista = cliente.get(reverse("mis_talleres:detalle", kwargs={"pk": taller.pk})).content.decode()
    assert 'badge text-bg-info">Bitácora' in lista
    _guardar(cliente, clase, TEXTO + " y del final")
    assert _bitacora(clase).texto.endswith("y del final")
    assert [
        e.detalle for e in Evento.objects.filter(accion=Evento.Accion.BITACORA_GUARDADA).order_by("fecha")
    ] == [
        {"nueva": True},
        {"nueva": False},
    ]
    assert "Bitácora borrada." in _guardar(cliente, clase, "   ")
    assert _bitacora(clase) is None


def test_clase_futura_suspendida_o_de_anio_cerrado(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    futura = crear_clase(taller, fecha=hoy() + timedelta(days=2))
    suspendida = crear_clase(taller, fecha=hoy() - timedelta(days=2), suspendida=True)
    cerrado = crear_anio(colegio_a, 2020, AnioEscolar.Estado.CERRADO)
    vieja = crear_clase(crear_taller(colegio_a, anio=cerrado), fecha=cerrado.inicio + timedelta(days=3))
    entrar(cliente, admin_a)
    assert "se podrá registrar desde ese día" in _guardar(cliente, futura, TEXTO)
    assert "está suspendida" in _guardar(cliente, suspendida, TEXTO)
    assert "está cerrado" in _guardar(cliente, vieja, TEXTO)
    with en_colegio(colegio_a):
        assert not Bitacora.objects.exists()


def test_nombre_de_inscrito_se_rechaza_sin_perder_lo_escrito(cliente, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a, crear_anio_en_curso(colegio_a))
    inscribir(taller, crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto"))
    clase = crear_clase(taller, fecha=hoy() - timedelta(days=1))
    entrar(cliente, docente_a)
    texto = "Hoy Martina Soto dirigió el calentamiento"
    html = _guardar(cliente, clase, texto)
    assert "El texto nombra a Martina Soto" in html and texto in html
    assert _bitacora(clase) is None


def test_admin_ve_la_marca_en_la_lista(cliente, admin_a, colegio_a):
    taller = crear_taller(colegio_a, anio=crear_anio_en_curso(colegio_a))
    crear_bitacora(crear_clase(taller, fecha=hoy() - timedelta(days=1)))
    entrar(cliente, admin_a)
    html = cliente.get(reverse("clases:taller", kwargs={"pk": taller.pk})).content.decode()
    assert 'badge text-bg-info">Bitácora' in html


def test_docente_ajeno_no_escribe(cliente, docente_a, colegio_a):
    clase = crear_clase(crear_taller(colegio_a, anio=crear_anio_en_curso(colegio_a)))
    entrar(cliente, docente_a)
    assert (
        cliente.enviar(reverse("clases:bitacora", kwargs={"pk": clase.pk}), {"texto": TEXTO}).status_code
        == 404
    )
    assert _bitacora(clase) is None


def test_texto_cifrado_y_fuera_de_la_auditoria(cliente, docente_a, colegio_a):
    taller = _taller_de(docente_a, colegio_a, crear_anio_en_curso(colegio_a))
    clase = crear_clase(taller, fecha=hoy() - timedelta(days=1))
    entrar(cliente, docente_a)
    _guardar(cliente, clase, TEXTO)
    with plataforma(), connection.cursor() as cur:  # lectura cruda: RLS la limitaría al colegio activo
        cur.execute("SELECT texto FROM clases_bitacora")
        (guardado,) = cur.fetchone()
    assert "repertorio" not in guardado
    assert all("repertorio" not in str(e.detalle) for e in Evento.objects.all())
