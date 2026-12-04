"""Planificación mensual y su revisión (spec 005, US1 y US2; research R2 y R3)."""

from datetime import date

from django.db import IntegrityError, transaction
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import Taller
from talent.catalogos.services.anios import exigir_editable
from talent.catalogos.services.talleres import Rechazo

from ..models import LARGO_OBSERVACION, MESES, Planificacion
from .textos import revisar

CAMPOS = ("habilidades", "recursos", "actividades")
ETIQUETAS = {"habilidades": "habilidades", "recursos": "recursos", "actividades": "actividades"}
NOMBRE_MES = dict(MESES)
Estado = Planificacion.Estado


def meses_del_anio(anio):
    """Meses que se cruzan con las fechas del año escolar, en orden."""
    meses, cursor = [], date(anio.inicio.year, anio.inicio.month, 1)
    while cursor <= anio.termino:
        meses.append(cursor.month)
        cursor = date(cursor.year + cursor.month // 12, cursor.month % 12 + 1, 1)
    return meses


def grilla_meses(anio):
    return [(m, NOMBRE_MES[m]) for m in meses_del_anio(anio)]


def meses_libres(taller):
    usados = set(taller.planificaciones.values_list("mes", flat=True))
    return [(m, NOMBRE_MES[m]) for m in meses_del_anio(taller.anio) if m not in usados]


def _bloquear(plan):
    plan = Planificacion.objects.select_for_update().select_related("taller__anio").get(pk=plan.pk)
    exigir_editable(plan.taller.anio)
    return plan


@transaction.atomic
def crear(request, taller, mes, datos):
    taller = Taller.objects.select_for_update().select_related("anio").get(pk=taller.pk)
    exigir_editable(taller.anio)
    if not taller.activo:
        raise Rechazo("El taller está desactivado.")
    if mes not in dict(meses_libres(taller)):
        raise Rechazo("Ese mes no está disponible: ya tiene planificación o no es del año escolar.")
    revisar(taller, **{c: datos.get(c, "") for c in CAMPOS})
    try:
        with transaction.atomic():
            plan = Planificacion.objects.create(
                taller=taller, mes=mes, **{c: datos.get(c, "") for c in CAMPOS}
            )
    except IntegrityError as error:
        raise Rechazo("Ese mes ya tiene planificación.") from error
    registrar_evento(Evento.Accion.PLANIFICACION_CREADA, request=request, recurso=plan, detalle={"mes": mes})
    return plan


@transaction.atomic
def editar(request, plan, datos):
    plan = _bloquear(plan)
    if not plan.editable:
        raise Rechazo(f"La planificación está «{plan.get_estado_display().lower()}»: no se puede editar.")
    revisar(plan.taller, **{c: datos.get(c, "") for c in CAMPOS})
    cambiados = [c for c in CAMPOS if getattr(plan, c) != datos.get(c, "")]
    for campo in CAMPOS:
        setattr(plan, campo, datos.get(campo, ""))
    plan.save()
    # Solo los nombres de los campos: nunca el contenido (FR-015).
    registrar_evento(
        Evento.Accion.PLANIFICACION_EDITADA, request=request, recurso=plan, detalle={"campos": cambiados}
    )
    return plan


@transaction.atomic
def enviar(request, plan):
    plan = _bloquear(plan)
    if not plan.editable:
        raise Rechazo(f"La planificación ya está «{plan.get_estado_display().lower()}».")
    faltan = [ETIQUETAS[c] for c in CAMPOS if not getattr(plan, c).strip()]
    if faltan:
        raise Rechazo(f"Para enviarla a revisión completa: {', '.join(faltan)}.")
    plan.estado = Estado.ENVIADA
    plan.save(update_fields=["estado", "modificado"])
    registrar_evento(
        Evento.Accion.PLANIFICACION_ENVIADA, request=request, recurso=plan, detalle={"mes": plan.mes}
    )
    return plan


@transaction.atomic
def eliminar(request, plan):
    plan = _bloquear(plan)
    if plan.estado != Estado.BORRADOR:
        raise Rechazo("Solo se puede eliminar un borrador.")
    pk, taller, mes = plan.pk, plan.taller, plan.mes
    plan.delete()
    registrar_evento(
        Evento.Accion.PLANIFICACION_ELIMINADA,
        request=request,
        recurso_tipo="planificacion",
        recurso_id=pk,
        detalle={"taller": str(taller.pk), "mes": mes},
    )
    return taller


def _revisada(plan, request):
    plan.revisada_por, plan.revisada_en = request.user, timezone.now()


@transaction.atomic
def aprobar(request, plan):
    plan = _bloquear(plan)
    if plan.estado != Estado.ENVIADA:
        raise Rechazo("Solo se puede aprobar una planificación enviada a revisión.")
    plan.estado = Estado.APROBADA
    _revisada(plan, request)
    plan.save()
    registrar_evento(
        Evento.Accion.PLANIFICACION_APROBADA, request=request, recurso=plan, detalle={"mes": plan.mes}
    )
    return plan


@transaction.atomic
def devolver(request, plan, observacion):
    observacion = (observacion or "").strip()
    if not observacion:
        raise Rechazo("Escribe la observación: es lo que el docente verá para corregir.")
    if len(observacion) > LARGO_OBSERVACION:
        raise Rechazo(f"La observación no puede superar {LARGO_OBSERVACION} caracteres.")
    plan = _bloquear(plan)
    if plan.estado not in (Estado.ENVIADA, Estado.APROBADA):
        raise Rechazo("Solo se puede devolver una planificación enviada o aprobada.")
    plan.estado, plan.observacion = Estado.OBSERVADA, observacion
    _revisada(plan, request)
    plan.save()
    registrar_evento(
        Evento.Accion.PLANIFICACION_DEVUELTA, request=request, recurso=plan, detalle={"mes": plan.mes}
    )
    return plan


def grilla(anio):
    """Filas (taller, [planificación o None por mes]) de los talleres activos del año (research R7)."""
    meses = meses_del_anio(anio)
    planes = {
        (p.taller_id, p.mes): p
        for p in Planificacion.objects.filter(taller__anio=anio).select_related("taller")
    }
    filas = [
        (taller, [planes.get((taller.pk, mes)) for mes in meses])
        for taller in anio.talleres.filter(activo=True).select_related("docente__usuario").order_by("nombre")
    ]
    return grilla_meses(anio), filas
