"""US4 · Inscripciones (FR-016–FR-018) y US5 · Mis talleres (FR-020)."""

from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import Inscripcion
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia

from .conftest import entrar
from .fabricas import crear_anio, crear_estudiante, crear_taller, inscribir


def _inscribir(cliente, taller, estudiante):
    url = reverse("talleres:inscribir", kwargs={"pk": taller.pk})
    return cliente.enviar(url, {"estudiante": estudiante.pk}, follow=True).content.decode()


def _activas(taller):
    with en_colegio(taller.colegio):
        return Inscripcion.objects.filter(taller=taller, activa=True).count()


def test_inscribir_hasta_el_cupo(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a, cupo=2)
    entrar(cliente, admin_a)
    for _ in range(2):
        assert "quedó inscrita/o" in _inscribir(cliente, taller, crear_estudiante(colegio_a))
    assert "llegó a su cupo de 2" in _inscribir(cliente, taller, crear_estudiante(colegio_a))
    assert _activas(taller) == 2
    assert Evento.objects.filter(accion=Evento.Accion.INSCRIPCION_CREADA).count() == 2


def test_no_se_inscribe_dos_veces(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a)
    estudiante = crear_estudiante(colegio_a)
    entrar(cliente, admin_a)
    _inscribir(cliente, taller, estudiante)
    assert "ya está inscrita/o" in _inscribir(cliente, taller, estudiante)
    assert _activas(taller) == 1


def test_choque_de_horario_del_estudiante(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    coro = crear_taller(colegio_a, nombre="Coro", bloques=[(1, "16:00", "17:00")])
    robotica = crear_taller(colegio_a, nombre="Robótica", bloques=[(1, "16:30", "17:30")])
    estudiante = crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto")
    inscribir(coro, estudiante)
    entrar(cliente, admin_a)
    html = _inscribir(cliente, robotica, estudiante)
    assert "ya tiene «Coro» el Lunes de 16:30 a 17:30" in html
    assert _activas(robotica) == 0


def test_baja_y_reinscripcion(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a, cupo=1)
    estudiante = crear_estudiante(colegio_a)
    inscripcion = inscribir(taller, estudiante)
    entrar(cliente, admin_a)
    cliente.enviar(reverse("talleres:baja_inscripcion", kwargs={"pk": inscripcion.pk}))
    inscripcion.refresh_from_db()
    assert not inscripcion.activa and inscripcion.baja is not None
    assert "quedó inscrita/o" in _inscribir(cliente, taller, crear_estudiante(colegio_a))  # liberó el cupo
    assert Evento.objects.filter(accion=Evento.Accion.INSCRIPCION_BAJA).exists()


def test_reinscribir_reactiva_la_misma_fila(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a)
    estudiante = crear_estudiante(colegio_a)
    inscripcion = inscribir(taller, estudiante)
    entrar(cliente, admin_a)
    cliente.enviar(reverse("talleres:baja_inscripcion", kwargs={"pk": inscripcion.pk}))
    _inscribir(cliente, taller, estudiante)
    with en_colegio(colegio_a):
        assert Inscripcion.objects.filter(taller=taller, estudiante=estudiante).count() == 1
    inscripcion.refresh_from_db()
    assert inscripcion.activa and inscripcion.baja is None


def test_estudiante_o_taller_inactivo(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a)
    inactivo = crear_estudiante(colegio_a)
    inactivo.activo = False
    with en_colegio(colegio_a):
        inactivo.save()
    entrar(cliente, admin_a)
    assert "está desactivada" in _inscribir(cliente, taller, inactivo)
    otro = crear_taller(colegio_a)
    cliente.enviar(reverse("talleres:desactivar", kwargs={"pk": otro.pk}))
    assert "taller está desactivado" in _inscribir(cliente, otro, crear_estudiante(colegio_a))


def test_estudiante_de_otro_colegio_no_se_puede_inscribir(cliente, admin_a, colegio_a, colegio_b):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a)
    ajeno = crear_estudiante(colegio_b)
    entrar(cliente, admin_a)
    assert "Elige a un estudiante de la lista." in _inscribir(cliente, taller, ajeno)
    assert _activas(taller) == 0


def test_candidatos_htmx(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a)
    martina = crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto")
    crear_estudiante(colegio_a, nombres="Martín", apellidos="Rojas")
    inscribir(taller, martina)
    entrar(cliente, admin_a)
    html = cliente.get(
        reverse("talleres:candidatos", kwargs={"pk": taller.pk}), {"q": "mart"}
    ).content.decode()
    assert "Rojas" in html and "Soto" not in html  # la ya inscrita no aparece
    assert 'name="estudiante"' in html


# --- Mis talleres -----------------------------------------------------------------------------------------


def test_docente_ve_solo_sus_talleres_sin_rut_ni_correo(cliente, docente_a, colegio_a):
    crear_anio(colegio_a)
    propio = crear_taller(colegio_a, nombre="Mi Taller", docente=Membresia.objects.get(usuario=docente_a))
    crear_taller(colegio_a, nombre="Taller Ajeno")
    inscribir(
        propio,
        crear_estudiante(
            colegio_a, nombres="Martina", apellidos="Soto", rut="12345678-5", correo="m@colegio.cl"
        ),
    )
    entrar(cliente, docente_a)
    lista = cliente.get(reverse("mis_talleres:lista")).content.decode()
    assert "Mi Taller" in lista and "Taller Ajeno" not in lista
    detalle = cliente.get(reverse("mis_talleres:detalle", kwargs={"pk": propio.pk})).content.decode()
    assert "Soto, Martina" in detalle and "5°B" in detalle
    assert "12345678" not in detalle and "12.345.678" not in detalle and "m@colegio.cl" not in detalle


def test_docente_no_abre_un_taller_ajeno(cliente, docente_a, colegio_a):
    crear_anio(colegio_a)
    ajeno = crear_taller(colegio_a)
    entrar(cliente, docente_a)
    assert cliente.get(reverse("mis_talleres:detalle", kwargs={"pk": ajeno.pk})).status_code == 404
    assert Evento.objects.filter(accion=Evento.Accion.ACCESO_ROL_DENEGADO, recurso_id=str(ajeno.pk)).exists()
