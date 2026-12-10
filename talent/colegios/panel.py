"""Indicadores de los paneles de la administradora y del docente (F-06, F-07; spec 009, R5).

Todo sobre el año activo. La regla del porcentaje y de las alertas sigue en `talent.reportes.services` (D44).
"""

from datetime import timedelta

from django.db.models import Exists, OuterRef
from django.utils import timezone

from talent.catalogos.models import Taller
from talent.catalogos.services import limites
from talent.catalogos.services.anios import anio_activo
from talent.clases.models import Asistencia, Clase, Planificacion
from talent.clases.services.clases import con_estado
from talent.reportes import services as reportes

DIAS_PROXIMOS = 7


def _pendientes(talleres, hoy):
    """Clases de días anteriores, no suspendidas, sin asistencia."""
    return (
        Clase.objects.filter(taller__in=talleres, suspendida=False, fecha__lt=hoy)
        .exclude(Exists(Asistencia.objects.filter(clase=OuterRef("pk"))))
        .count()
    )


def _alertas(talleres, anio, umbral):
    return len(reportes.alertas(talleres, reportes.periodo_por_defecto(anio), umbral))


def indicadores_admin(request):
    anio, hoy, umbral = anio_activo(), timezone.localdate(), request.colegio.umbral_alerta
    datos = {"anio": anio, "uso": limites.uso(anio), "umbral": umbral}
    if anio is None:
        return datos
    talleres = list(Taller.objects.filter(anio=anio, activo=True).select_related("docente__usuario"))
    datos.update(
        hoy=con_estado(Clase.objects.filter(taller__in=talleres, fecha=hoy).select_related("taller")),
        pendientes=_pendientes(talleres, hoy),
        alertas=_alertas(talleres, anio, umbral),
        por_revisar=Planificacion.objects.filter(
            taller__anio=anio, estado=Planificacion.Estado.ENVIADA
        ).count(),
    )
    if anio.inicio <= hoy <= anio.termino:
        mes = reportes.periodo_del_mes(anio, hoy.month)
        datos["mes"] = mes
        datos["porcentaje_mes"] = reportes.resumen_general(talleres, mes, umbral)["porcentaje"]
    return datos


def indicadores_docente(request):
    anio, hoy, umbral = anio_activo(), timezone.localdate(), request.colegio.umbral_alerta
    datos = {"anio": anio, "umbral": umbral}
    if anio is None:
        return datos
    talleres = list(Taller.objects.filter(anio=anio, activo=True, docente=request.membresia))
    proximas = Clase.objects.filter(
        taller__in=talleres, fecha__range=(hoy, hoy + timedelta(days=DIAS_PROXIMOS))
    )
    datos.update(
        talleres=talleres,
        proximas=con_estado(proximas.select_related("taller")),
        pendientes=_pendientes(talleres, hoy),
        alertas=_alertas(talleres, anio, umbral),
        observadas=Planificacion.objects.filter(
            taller__in=talleres, estado=Planificacion.Estado.OBSERVADA
        ).select_related("taller"),
    )
    return datos
