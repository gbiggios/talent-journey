"""Períodos sin clases: feriados y vacaciones de cada colegio (spec 004, US1; research R2)."""

from django.db import transaction

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import AnioEscolar
from talent.catalogos.services.anios import exigir_editable

from ..models import Clase, PeriodoSinClases
from .clases import validar_rango


@transaction.atomic
def crear_periodo(request, anio, desde, hasta, descripcion):
    """Crea el período y suspende las clases de esas fechas que aún no tienen asistencia (FR-002)."""
    anio = AnioEscolar.objects.select_for_update().get(pk=anio.pk)
    exigir_editable(anio)
    validar_rango(anio, desde, hasta)
    periodo = PeriodoSinClases.objects.create(anio=anio, desde=desde, hasta=hasta, descripcion=descripcion)
    afectadas = Clase.objects.filter(
        taller__anio=anio, fecha__range=(desde, hasta), suspendida=False, asistencias__isnull=True
    )
    suspendidas = Clase.objects.filter(pk__in=list(afectadas.values_list("pk", flat=True))).update(
        suspendida=True, motivo_suspension=Clase.Motivo.FERIADO
    )
    registrar_evento(
        Evento.Accion.PERIODO_SIN_CLASES_CREADO,
        request=request,
        recurso=periodo,
        detalle={"suspendidas": suspendidas},
    )
    return periodo, suspendidas


def quitar_periodo(request, periodo):
    """Quitar un período no reactiva las clases que suspendió (se reactivan una a una)."""
    exigir_editable(periodo.anio)
    pk, anio = periodo.pk, periodo.anio
    periodo.delete()
    registrar_evento(
        Evento.Accion.PERIODO_SIN_CLASES_QUITADO,
        request=request,
        recurso_tipo="periodosinclases",
        recurso_id=pk,
        detalle={"anio": str(anio.pk)},
    )
    return anio
