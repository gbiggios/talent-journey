"""Retención configurable (plan §7; spec 008, US4; research R5).

Un año escolar **cerrado** vence cuando su año más la retención del colegio es menor que el año en curso. De
un año vencido se borran bitácoras y planificaciones y las notas de inasistencia, y se anonimiza a quien tenga
todas sus inscripciones en años vencidos. Los años activos o en preparación nunca se tocan.
"""

from django.db import transaction
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import AnioEscolar, Estudiante
from talent.clases.models import Asistencia, Bitacora, Planificacion
from talent.colegios.contexto import en_colegio

from .titulares import borrar_identidad


def cambiar(request, colegio, anios):
    antes = colegio.retencion_anios
    if antes == anios:
        return False
    colegio.retencion_anios = anios
    colegio.save(update_fields=["retencion_anios"])
    registrar_evento(
        Evento.Accion.RETENCION_CAMBIADA, request=request, detalle={"antes": antes, "despues": anios}
    )
    return True


def anios_vencidos(colegio, hoy=None):
    limite = (hoy or timezone.localdate()).year - colegio.retencion_anios
    return AnioEscolar.objects.filter(estado=AnioEscolar.Estado.CERRADO, anio__lt=limite).order_by("anio")


def _alcance(colegio, hoy=None):
    vencidos = list(anios_vencidos(colegio, hoy))
    vigentes = AnioEscolar.objects.exclude(pk__in=[a.pk for a in vencidos])
    return {
        "anios": vencidos,
        "bitacoras": Bitacora.objects.filter(clase__taller__anio__in=vencidos),
        "planificaciones": Planificacion.objects.filter(taller__anio__in=vencidos),
        "notas": Asistencia.objects.filter(clase__taller__anio__in=vencidos, nota__isnull=False),
        "estudiantes": Estudiante.objects.filter(
            anonimizado_en__isnull=True, inscripciones__taller__anio__in=vencidos
        )
        .exclude(inscripciones__taller__anio__in=vigentes)
        .distinct(),
    }


def vista_previa(colegio, hoy=None):
    """Lo que se borraría o anonimizaría hoy (FR-009). Debe llamarse con el colegio en contexto."""
    alcance = _alcance(colegio, hoy)
    return {"anios": alcance["anios"], **{k: v.count() for k, v in alcance.items() if k != "anios"}}


def aplicar(colegio, aplicar=False, hoy=None):
    """Aplica la retención de un colegio; sin `aplicar` todo se revierte al final (FR-010)."""
    with en_colegio(colegio), transaction.atomic():
        alcance = _alcance(colegio, hoy)
        conteos = {"anios": [a.anio for a in alcance["anios"]]}
        conteos["bitacoras"] = alcance["bitacoras"].delete()[0]
        conteos["planificaciones"] = alcance["planificaciones"].delete()[0]
        conteos["notas"] = alcance["notas"].update(nota=None)
        estudiantes = list(alcance["estudiantes"])
        for estudiante in estudiantes:
            borrar_identidad(estudiante)
        conteos["estudiantes"] = len(estudiantes)
        hubo = any(v for k, v in conteos.items() if k != "anios")
        if aplicar and hubo:
            registrar_evento(Evento.Accion.RETENCION_APLICADA, colegio=colegio, detalle=conteos)
        if not aplicar:
            transaction.set_rollback(True)
    return conteos
