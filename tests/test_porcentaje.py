"""US4 · Porcentaje de asistencia (FR-014, FR-015; A-40)."""

from datetime import timedelta

from django.urls import reverse

from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia
from talent.reportes.services import informe_taller, periodo_por_defecto

from .conftest import entrar
from .fabricas import (
    crear_anio_en_curso,
    crear_clase,
    crear_estudiante,
    crear_taller,
    docente_de,
    hoy,
    inscribir,
    registrar,
)


def _pasadas(taller, n):
    return [crear_clase(taller, fecha=hoy() - timedelta(days=7 * (i + 1))) for i in range(n)]


def _resumen(taller):
    with en_colegio(taller.colegio):
        return informe_taller(taller, periodo_por_defecto(taller.anio))


def _fila(resumen, estudiante):
    return next(f for f in resumen["filas"] if f["estudiante_id"] == estudiante.pk)


def test_presente_en_tres_de_cuatro(colegio_a):
    taller = crear_taller(colegio_a, anio=crear_anio_en_curso(colegio_a))
    estudiante = crear_estudiante(colegio_a)
    inscribir(taller, estudiante)
    for i, clase in enumerate(_pasadas(taller, 4)):
        registrar(clase, estudiante, presente=i != 0)
    assert _fila(_resumen(taller), estudiante)["porcentaje"] == 75


def test_excluye_suspendidas_futuras_y_pendientes(colegio_a):
    taller = crear_taller(colegio_a, anio=crear_anio_en_curso(colegio_a))
    estudiante = crear_estudiante(colegio_a)
    inscribir(taller, estudiante)
    presente, ausente, _pendiente = _pasadas(taller, 3)
    registrar(presente, estudiante)
    registrar(ausente, estudiante, presente=False)
    crear_clase(taller, fecha=hoy() - timedelta(days=1), suspendida=True)
    crear_clase(taller, fecha=hoy() + timedelta(days=7))
    resumen = _resumen(taller)
    assert _fila(resumen, estudiante)["porcentaje"] == 50
    assert resumen["porcentaje"] == 50 and resumen["registradas"] == 2 and resumen["pendientes"] == 1


def test_inscrito_a_mitad_de_anio_solo_cuenta_sus_clases(colegio_a):
    taller = crear_taller(colegio_a, anio=crear_anio_en_curso(colegio_a))
    antiguo, nuevo = crear_estudiante(colegio_a), crear_estudiante(colegio_a)
    inscribir(taller, antiguo)
    inscribir(taller, nuevo, alta=hoy() - timedelta(days=10))
    clases = _pasadas(taller, 4)  # hace 1, 2, 3 y 4 semanas
    vieja, reciente = clases[2], clases[0]
    registrar(vieja, antiguo, presente=False)
    registrar(reciente, antiguo)
    registrar(reciente, nuevo)
    resumen = _resumen(taller)
    assert _fila(resumen, nuevo)["porcentaje"] == 100 and _fila(resumen, nuevo)["total"] == 1
    assert _fila(resumen, antiguo)["porcentaje"] == 50


def test_la_baja_no_cambia_el_porcentaje_del_taller(cliente, admin_a, colegio_a):
    taller = crear_taller(colegio_a, anio=crear_anio_en_curso(colegio_a))
    uno, otro = crear_estudiante(colegio_a, apellidos="Uno"), crear_estudiante(colegio_a, apellidos="Otro")
    inscripcion = inscribir(taller, uno)
    inscribir(taller, otro)
    (clase,) = _pasadas(taller, 1)
    registrar(clase, uno)
    registrar(clase, otro, presente=False)
    antes = _resumen(taller)["porcentaje"]
    entrar(cliente, admin_a)
    cliente.enviar(reverse("talleres:baja_inscripcion", kwargs={"pk": inscripcion.pk}))
    resumen = _resumen(taller)
    assert resumen["porcentaje"] == antes == 50
    assert {f["apellidos"] for f in resumen["filas"]} == {"Uno", "Otro"}


def test_sin_registros_muestra_guion(cliente, admin_a, colegio_a):
    taller = crear_taller(colegio_a, anio=crear_anio_en_curso(colegio_a))
    assert _resumen(taller)["porcentaje"] is None
    entrar(cliente, admin_a)
    html = cliente.get(reverse("reportes:taller", kwargs={"pk": taller.pk})).content.decode()
    assert '<div class="fs-3" data-prueba="porcentaje">—</div>' in html


def test_resumen_para_el_docente_responsable_y_no_para_otro(cliente, otro_cliente, docente_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    propio = crear_taller(colegio_a, anio=anio, docente=Membresia.objects.get(usuario=docente_a))
    entrar(cliente, docente_a)
    assert cliente.get(reverse("reportes:taller", kwargs={"pk": propio.pk})).status_code == 200
    entrar(otro_cliente, docente_de(colegio_a).usuario)
    assert otro_cliente.get(reverse("reportes:taller", kwargs={"pk": propio.pk})).status_code == 404
