"""US1 · Año escolar (FR-001–FR-005)."""

from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import AnioEscolar, BloqueHorario, Taller
from talent.colegios.contexto import en_colegio

from .conftest import entrar
from .fabricas import crear_anio, crear_estudiante, crear_taller, inscribir


def _anios(colegio):
    with en_colegio(colegio):
        return {a.anio: a.estado for a in AnioEscolar.objects.all()}


def _crear(cliente, anio, inicio=None, termino=None):
    return cliente.enviar(
        reverse("anios:nuevo"),
        {"anio": anio, "inicio": inicio or f"{anio}-03-01", "termino": termino or f"{anio}-12-15"},
        follow=True,
    )


def test_crear_y_activar_el_primer_anio(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    respuesta = _crear(cliente, 2026)
    assert "Año 2026 creado en preparación" in respuesta.content.decode()
    with en_colegio(colegio_a):
        anio = AnioEscolar.objects.get()
    cliente.enviar(reverse("anios:activar", kwargs={"pk": anio.pk}))
    assert _anios(colegio_a) == {2026: "activo"}
    assert Evento.objects.filter(accion=Evento.Accion.ANIO_ACTIVADO, recurso_id=str(anio.pk)).exists()


def test_anio_duplicado_y_fechas_invalidas(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    _crear(cliente, 2026)
    assert "Ese año ya existe" in _crear(cliente, 2026).content.decode()
    assert "posterior al inicio" in _crear(cliente, 2027, "2027-12-01", "2027-03-01").content.decode()
    assert _anios(colegio_a) == {2026: "preparacion"}


def test_activar_cierra_el_anterior_y_hay_un_solo_activo(cliente, admin_a, colegio_a):
    crear_anio(colegio_a, 2026)
    siguiente = crear_anio(colegio_a, 2027, AnioEscolar.Estado.PREPARACION)
    entrar(cliente, admin_a)
    cliente.enviar(reverse("anios:activar", kwargs={"pk": siguiente.pk}))
    assert _anios(colegio_a) == {2026: "cerrado", 2027: "activo"}


def test_un_anio_cerrado_no_se_reabre(cliente, admin_a, colegio_a):
    viejo = crear_anio(colegio_a, 2025, AnioEscolar.Estado.CERRADO)
    crear_anio(colegio_a, 2026)
    entrar(cliente, admin_a)
    respuesta = cliente.enviar(reverse("anios:activar", kwargs={"pk": viejo.pk}), follow=True)
    assert "está cerrado" in respuesta.content.decode()
    assert _anios(colegio_a)[2025] == "cerrado"


def test_anio_cerrado_es_de_solo_lectura(cliente, admin_a, colegio_a):
    cerrado = crear_anio(colegio_a, 2025, AnioEscolar.Estado.CERRADO)
    taller = crear_taller(colegio_a, anio=cerrado, bloques=[(1, "16:00", "17:00")])
    estudiante = crear_estudiante(colegio_a)
    entrar(cliente, admin_a)

    cliente.enviar(
        reverse("talleres:agregar_bloque", kwargs={"pk": taller.pk}),
        {"dia": 2, "inicio": "10:00", "fin": "11:00"},
    )
    cliente.enviar(reverse("talleres:inscribir", kwargs={"pk": taller.pk}), {"estudiante": estudiante.pk})
    cliente.enviar(reverse("talleres:desactivar", kwargs={"pk": taller.pk}))
    editar = cliente.get(reverse("talleres:editar", kwargs={"pk": taller.pk}), follow=True)

    assert "está cerrado" in editar.content.decode()
    with en_colegio(colegio_a):
        assert BloqueHorario.objects.filter(taller=taller).count() == 1
        assert not taller.inscripciones.exists()
        assert Taller.objects.get(pk=taller.pk).activo
    detalle = cliente.get(reverse("talleres:detalle", kwargs={"pk": taller.pk})).content.decode()
    assert "Agregar bloque" not in detalle and "Editar" not in detalle


def test_copiar_talleres_sin_inscripciones(cliente, admin_a, colegio_a):
    crear_anio(colegio_a, 2026)
    original = crear_taller(colegio_a, nombre="Orquesta", cupo=20, bloques=[(1, "16:00", "17:30")])
    crear_taller(colegio_a, nombre="Coro", bloques=[(3, "16:00", "17:00")])
    inscribir(original, crear_estudiante(colegio_a))
    destino = crear_anio(colegio_a, 2027, AnioEscolar.Estado.PREPARACION)
    crear_taller(colegio_a, anio=destino, nombre="coro")  # ya existe en el destino: se omite

    entrar(cliente, admin_a)
    respuesta = cliente.enviar(reverse("anios:copiar", kwargs={"pk": destino.pk}), follow=True)
    html = respuesta.content.decode()
    assert "Se copiaron 1 talleres" in html and "Omitidos" in html and "Coro" in html
    with en_colegio(colegio_a):
        copia = Taller.objects.get(anio=destino, nombre="Orquesta")
        assert (
            copia.cupo == 20 and copia.sala_id == original.sala_id and copia.docente_id == original.docente_id
        )
        assert [(b.dia, str(b.inicio)) for b in copia.bloques.all()] == [(1, "16:00:00")]
        assert not copia.inscripciones.exists()


def test_selector_de_anio_en_vista(cliente, admin_a, colegio_a):
    crear_anio(colegio_a, 2026)
    otro = crear_anio(colegio_a, 2027, AnioEscolar.Estado.PREPARACION)
    crear_taller(colegio_a, nombre="Solo2026")
    entrar(cliente, admin_a)
    assert "Solo2026" in cliente.get(reverse("talleres:lista")).content.decode()
    html = cliente.get(reverse("talleres:lista"), {"anio": otro.pk}).content.decode()
    assert "Solo2026" not in html and "Talleres 2027" in html
    assert "Talleres 2027" in cliente.get(reverse("talleres:lista")).content.decode()  # queda en la sesión


def test_docente_no_gestiona_anios(cliente, docente_a):
    entrar(cliente, docente_a)
    assert cliente.get(reverse("anios:lista")).status_code == 403
