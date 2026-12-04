"""Clases: generar desde el horario, crear, editar, suspender, reactivar y eliminar (spec 004, US1 y US3).

Una clase con asistencia ya ocurrió: no se suspende, no se mueve y no se elimina (research R10).
"""

from datetime import timedelta

from django.db import transaction
from django.db.models import Count, Exists, OuterRef
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import AnioEscolar, Taller
from talent.catalogos.services.anios import exigir_editable
from talent.catalogos.services.talleres import Rechazo
from talent.colegios.contexto import requerir_colegio_actual

from ..models import Bitacora, Clase, PeriodoSinClases

ESTADOS = {
    "suspendida": ("Suspendida", "text-bg-secondary"),
    "registrada": ("Con asistencia", "text-bg-success"),
    "pendiente": ("Pendiente de registrar", "text-bg-warning"),
    "programada": ("Programada", "text-bg-light border"),
}


def con_estado(clases):
    """Anota cada clase con su estado para mostrarlo (FR-008)."""
    hoy = timezone.localdate()
    if not clases.query.order_by:  # Meta.ordering no se aplica a consultas con GROUP BY
        clases = clases.order_by("fecha", "inicio")
    clases = list(
        clases.annotate(
            n_asistencias=Count("asistencias"),
            con_bitacora=Exists(Bitacora.objects.filter(clase=OuterRef("pk"))),
        )
    )
    for clase in clases:
        if clase.suspendida:
            clave = "suspendida"
        elif clase.n_asistencias:
            clave = "registrada"
        elif clase.fecha <= hoy:
            clave = "pendiente"
        else:
            clave = "programada"
        clase.estado, clase.estado_css = ESTADOS[clave]
        clase.estado_clave = clave
    return clases


def validar_rango(anio, desde, hasta):
    if desde > hasta:
        raise Rechazo("La fecha de término debe ser igual o posterior a la de inicio.")
    if desde < anio.inicio or hasta > anio.termino:
        raise Rechazo(
            f"Las fechas deben estar dentro del año escolar {anio} "
            f"({anio.inicio:%d-%m-%Y} al {anio.termino:%d-%m-%Y})."
        )


def dias_sin_clases(anio, desde, hasta):
    dias = set()
    for periodo in PeriodoSinClases.objects.filter(anio=anio, desde__lte=hasta, hasta__gte=desde):
        dia = max(periodo.desde, desde)
        while dia <= min(periodo.hasta, hasta):
            dias.add(dia)
            dia += timedelta(days=1)
    return dias


def generar_en_rango(taller, desde, hasta, sin_clases):
    bloques = list(taller.bloques.all())
    existentes = set(
        Clase.objects.filter(taller=taller, fecha__range=(desde, hasta)).values_list("fecha", "inicio")
    )
    colegio = requerir_colegio_actual()  # bulk_create no pasa por save()
    nuevas, resumen = [], {"creadas": 0, "existentes": 0, "sin_clases": 0}
    dia = desde
    while dia <= hasta:
        for bloque in bloques:
            if dia.isoweekday() != bloque.dia:
                continue
            if dia in sin_clases:
                resumen["sin_clases"] += 1
            elif (dia, bloque.inicio) in existentes:
                resumen["existentes"] += 1
            else:
                nuevas.append(
                    Clase(colegio=colegio, taller=taller, fecha=dia, inicio=bloque.inicio, fin=bloque.fin)
                )
        dia += timedelta(days=1)
    resumen["creadas"] = len(Clase.objects.bulk_create(nuevas, ignore_conflicts=True))
    return resumen


@transaction.atomic
def generar_taller(request, taller, desde, hasta):
    taller = Taller.objects.select_for_update().select_related("anio").get(pk=taller.pk)
    exigir_editable(taller.anio)
    if not taller.activo:
        raise Rechazo("El taller está desactivado: no se le generan clases.")
    validar_rango(taller.anio, desde, hasta)
    if not taller.bloques.exists():
        raise Rechazo(f"«{taller}» no tiene horario: agrega sus bloques antes de generar clases.")
    resumen = generar_en_rango(taller, desde, hasta, dias_sin_clases(taller.anio, desde, hasta))
    registrar_evento(Evento.Accion.CLASES_GENERADAS, request=request, recurso=taller, detalle=resumen)
    return resumen


@transaction.atomic
def generar_anio(request, anio, desde, hasta):
    """Genera las clases de todos los talleres activos del año (FR-003)."""
    anio = AnioEscolar.objects.select_for_update().get(pk=anio.pk)
    exigir_editable(anio)
    validar_rango(anio, desde, hasta)
    sin_clases = dias_sin_clases(anio, desde, hasta)
    total = {"creadas": 0, "existentes": 0, "sin_clases": 0, "talleres": 0, "sin_horario": 0}
    for taller in anio.talleres.filter(activo=True).select_for_update():
        if not taller.bloques.exists():
            total["sin_horario"] += 1
            continue
        for clave, valor in generar_en_rango(taller, desde, hasta, sin_clases).items():
            total[clave] += valor
        total["talleres"] += 1
    registrar_evento(Evento.Accion.CLASES_GENERADAS, request=request, recurso=anio, detalle=total)
    return total


def _choque(taller, fecha, inicio, fin, excluir=None):
    """Otra clase no suspendida ese día que se superpone en el mismo taller, sala o docente (research R9)."""
    otras = (
        Clase.objects.filter(
            taller__anio=taller.anio, fecha=fecha, suspendida=False, inicio__lt=fin, fin__gt=inicio
        )
        .exclude(pk=getattr(excluir, "pk", None))
        .select_related("taller", "taller__sala")
    )
    cuando = f"el {fecha:%d-%m-%Y} de {inicio:%H:%M} a {fin:%H:%M}"
    for otra in otras:
        if otra.taller_id == taller.pk:
            raise Rechazo(f"«{taller}» ya tiene una clase que se superpone {cuando}.")
        if otra.taller.sala_id == taller.sala_id:
            raise Rechazo(f"La sala «{taller.sala}» ya está ocupada {cuando} por el taller «{otra.taller}».")
        if otra.taller.docente_id == taller.docente_id:
            raise Rechazo(f"El docente ya dicta «{otra.taller}» {cuando}.")


def _validar_clase(taller, fecha, inicio, fin, excluir=None):
    if inicio >= fin:
        raise Rechazo("La hora de término debe ser posterior a la de inicio.")
    if not taller.anio.inicio <= fecha <= taller.anio.termino:
        raise Rechazo(f"La fecha debe estar dentro del año escolar {taller.anio}.")
    _choque(taller, fecha, inicio, fin, excluir)


@transaction.atomic
def crear_clase(request, taller, fecha, inicio, fin):
    AnioEscolar.objects.select_for_update().get(
        pk=taller.anio_id
    )  # serializa los cambios de calendario del año
    exigir_editable(taller.anio)
    if not taller.activo:
        raise Rechazo("El taller está desactivado.")
    _validar_clase(taller, fecha, inicio, fin)
    clase = Clase.objects.create(taller=taller, fecha=fecha, inicio=inicio, fin=fin)
    registrar_evento(Evento.Accion.CLASE_CREADA, request=request, recurso=clase)
    return clase


def _bloquear_sin_asistencia(clase):
    clase = Clase.objects.select_for_update().select_related("taller__anio", "taller__sala").get(pk=clase.pk)
    exigir_editable(clase.taller.anio)
    if clase.asistencias.exists():
        raise Rechazo("La clase ya tiene asistencia registrada: ya ocurrió y no se puede cambiar.")
    return clase


@transaction.atomic
def editar_clase(request, clase, fecha, inicio, fin):
    clase = _bloquear_sin_asistencia(clase)
    _validar_clase(clase.taller, fecha, inicio, fin, excluir=clase)
    cambiados = [c for c, v in (("fecha", fecha), ("inicio", inicio), ("fin", fin)) if getattr(clase, c) != v]
    clase.fecha, clase.inicio, clase.fin = fecha, inicio, fin
    clase.save()
    registrar_evento(
        Evento.Accion.CLASE_EDITADA, request=request, recurso=clase, detalle={"campos": cambiados}
    )
    return clase


@transaction.atomic
def suspender(request, clase, motivo):
    """Devuelve False si ya estaba suspendida (suspender dos veces no tiene efecto, FR-006)."""
    clase = _bloquear_sin_asistencia(clase)
    if clase.suspendida:
        return False
    clase.suspendida, clase.motivo_suspension = True, motivo
    clase.save(update_fields=["suspendida", "motivo_suspension", "modificado"])
    registrar_evento(
        Evento.Accion.CLASE_SUSPENDIDA, request=request, recurso=clase, detalle={"motivo": motivo}
    )
    return True


@transaction.atomic
def reactivar(request, clase):
    clase = Clase.objects.select_for_update().select_related("taller__anio").get(pk=clase.pk)
    exigir_editable(clase.taller.anio)
    if not clase.suspendida:
        return False
    clase.suspendida, clase.motivo_suspension = False, ""
    clase.save(update_fields=["suspendida", "motivo_suspension", "modificado"])
    registrar_evento(Evento.Accion.CLASE_REACTIVADA, request=request, recurso=clase)
    return True


@transaction.atomic
def eliminar(request, clase):
    clase = _bloquear_sin_asistencia(clase)
    pk, taller = clase.pk, clase.taller
    clase.delete()
    registrar_evento(
        Evento.Accion.CLASE_ELIMINADA,
        request=request,
        recurso_tipo="clase",
        recurso_id=pk,
        detalle={"taller": str(taller.pk)},
    )
    return taller
