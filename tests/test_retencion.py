"""US4 · Retención configurable (spec 008, FR-007 a FR-010)."""

import io
from datetime import date

from django.core.management import call_command
from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import AnioEscolar, Estudiante
from talent.clases.models import Asistencia, Bitacora, Planificacion
from talent.colegios.contexto import en_colegio
from talent.privacidad.services import retencion

from .conftest import entrar
from .fabricas import (
    crear_anio,
    crear_bitacora,
    crear_clase,
    crear_estudiante,
    crear_planificacion,
    crear_taller,
    inscribir,
    registrar,
)

HOY = date(2026, 6, 1)
CERRADO = AnioEscolar.Estado.CERRADO


def _escenario(colegio):
    """2022 cerrado (vence con 2 años) y 2026 activo; uno solo estuvo en 2022 y otro en los dos."""
    viejo = crear_taller(colegio, anio=crear_anio(colegio, 2022, estado=CERRADO), nombre="Coro 2022")
    nuevo = crear_taller(colegio, anio=crear_anio(colegio, 2026), nombre="Coro 2026")
    solo = crear_estudiante(colegio, nombres="Solo", apellidos="Antiguo", rut="12345678-5")
    ambos = crear_estudiante(colegio, nombres="Sigue", apellidos="Vigente")
    for estudiante in (solo, ambos):
        inscribir(viejo, estudiante)
    inscribir(nuevo, ambos)
    clase = crear_clase(viejo, fecha=date(2022, 5, 2))
    registrar(clase, solo, presente=False, nota="Nota de 2022")
    registrar(clase, ambos, presente=False, nota="Otra nota de 2022")
    actual = crear_clase(nuevo, fecha=date(2026, 5, 4))
    registrar(actual, ambos, presente=False, nota="Nota de 2026")
    crear_bitacora(clase, texto="Bitácora de 2022")
    crear_bitacora(actual, texto="Bitácora de 2026")
    crear_planificacion(viejo, mes=5)
    crear_planificacion(nuevo, mes=5)
    return solo, ambos


def _estado(colegio):
    with en_colegio(colegio):
        return {
            "bitacoras": Bitacora.objects.count(),
            "planificaciones": Planificacion.objects.count(),
            "notas": Asistencia.objects.filter(nota__isnull=False).count(),
            "anonimizados": Estudiante.objects.filter(anonimizado_en__isnull=False).count(),
        }


def test_anios_vencidos_solo_cerrados_y_fuera_de_plazo(colegio_a):
    for anio, estado in (
        (2021, CERRADO),
        (2023, CERRADO),
        (2024, CERRADO),
        (2020, AnioEscolar.Estado.PREPARACION),
    ):
        crear_anio(colegio_a, anio, estado=estado)
    with en_colegio(colegio_a):
        assert [a.anio for a in retencion.anios_vencidos(colegio_a, HOY)] == [2021, 2023]
        colegio_a.retencion_anios = 1
        assert [a.anio for a in retencion.anios_vencidos(colegio_a, HOY)] == [2021, 2023, 2024]


def test_la_prueba_no_cambia_nada_y_aplicar_si(colegio_a):
    solo, ambos = _escenario(colegio_a)
    antes = _estado(colegio_a)
    conteos = retencion.aplicar(colegio_a, aplicar=False, hoy=HOY)
    assert conteos == {"anios": [2022], "bitacoras": 1, "planificaciones": 1, "notas": 2, "estudiantes": 1}
    assert _estado(colegio_a) == antes
    assert not Evento.objects.filter(accion=Evento.Accion.RETENCION_APLICADA).exists()

    retencion.aplicar(colegio_a, aplicar=True, hoy=HOY)
    assert _estado(colegio_a) == {"bitacoras": 1, "planificaciones": 1, "notas": 1, "anonimizados": 1}
    with en_colegio(colegio_a):
        assert Estudiante.objects.get(pk=solo.pk).anonimizado
        sigue = Estudiante.objects.get(pk=ambos.pk)
        assert not sigue.anonimizado and sigue.nombres == "Sigue"
        assert Asistencia.objects.get(estudiante=ambos, nota__isnull=False).nota == "Nota de 2026"
        assert Bitacora.objects.get().texto == "Bitácora de 2026"
    evento = Evento.objects.get(accion=Evento.Accion.RETENCION_APLICADA)
    assert evento.colegio == colegio_a and evento.detalle["estudiantes"] == 1

    assert retencion.aplicar(colegio_a, aplicar=True, hoy=HOY)["estudiantes"] == 0  # ya no queda nada
    assert Evento.objects.filter(accion=Evento.Accion.RETENCION_APLICADA).count() == 1


def test_el_comando_recorre_los_colegios(colegio_a, colegio_b):
    _escenario(colegio_a)
    salida = io.StringIO()
    call_command("aplicar_retencion", stdout=salida)  # hoy real: 2022 + 2 < año en curso
    texto = salida.getvalue()
    assert "Colegio A: años vencidos 2022 · 1 estudiantes anonimizados" in texto
    assert "Colegio B: ningún año vencido (retención 2 años)." in texto
    assert "Prueba: no se guardó nada" in texto
    assert _estado(colegio_a)["anonimizados"] == 0
    call_command("aplicar_retencion", "--colegio", "Colegio A", "--aplicar", stdout=io.StringIO())
    assert _estado(colegio_a)["anonimizados"] == 1


def test_la_pantalla_muestra_y_cambia_la_retencion(cliente, admin_a, colegio_a):
    _escenario(colegio_a)
    entrar(cliente, admin_a)
    html = cliente.get(reverse("privacidad:inicio")).content.decode()
    assert "Años vencidos: 2022." in html and "1 estudiante se anonimizaría." in html
    respuesta = cliente.enviar(reverse("privacidad:inicio"), {"retencion_anios": 5}, follow=True)
    assert "Retención actualizada a 5 años." in respuesta.content.decode()
    assert "Ningún año cerrado vence" in respuesta.content.decode()
    evento = Evento.objects.get(accion=Evento.Accion.RETENCION_CAMBIADA)
    assert evento.detalle == {"antes": 2, "despues": 5} and evento.actor == admin_a
    respuesta = cliente.enviar(reverse("privacidad:inicio"), {"retencion_anios": 0})
    assert "Mínimo 1 año." in respuesta.content.decode()
    colegio_a.refresh_from_db()
    assert colegio_a.retencion_anios == 5
