"""Informes de asistencia por año y período (spec 006, research R3–R6).

La regla del porcentaje vive solo aquí: presentes sobre asistencias registradas en clases no suspendidas del
período (A-40). Cada informe usa un número fijo de consultas agregadas.
"""

import calendar
from dataclasses import dataclass
from datetime import date

from django.db.models import Count, Exists, F, OuterRef, Q
from django.utils import timezone

from talent.catalogos.models import Inscripcion, Taller
from talent.clases.acceso import es_admin
from talent.clases.models import Asistencia, Clase

UMBRAL = 75
MIN_CLASES = 3
SIN_INFORMAR = Asistencia.Motivo.SIN_INFORMAR

CONTAR = {
    "presentes": Count("pk", filter=Q(presente=True)),
    "justificadas": Count("pk", filter=Q(presente=False) & ~Q(motivo=SIN_INFORMAR)),
    "sin_justificar": Count("pk", filter=Q(presente=False, motivo=SIN_INFORMAR)),
    "total": Count("pk"),
}


class PeriodoInvalido(Exception):
    pass


@dataclass(frozen=True)
class Periodo:
    anio: object
    desde: date
    hasta: date

    def __str__(self):
        return f"del {self.desde:%d-%m-%Y} al {self.hasta:%d-%m-%Y}"


def porcentaje(presentes, total):
    return round(100 * presentes / total) if total else None


# --- Período ----------------------------------------------------------------------------------------------


def periodo_por_defecto(anio):
    """Del inicio del año a hoy (o al término, si ya pasó)."""
    return Periodo(anio, anio.inicio, min(max(timezone.localdate(), anio.inicio), anio.termino))


def periodo_del_mes(anio, mes):
    """El mes, recortado a las fechas del año escolar."""
    for agno in range(anio.inicio.year, anio.termino.year + 1):
        desde = max(date(agno, mes, 1), anio.inicio)
        hasta = min(date(agno, mes, calendar.monthrange(agno, mes)[1]), anio.termino)
        if desde <= hasta:
            return Periodo(anio, desde, hasta)
    raise PeriodoInvalido(f"Ese mes no es parte del año escolar {anio}.")


def periodo_entre(anio, desde, hasta):
    if desde > hasta:
        raise PeriodoInvalido("La fecha de término es anterior a la de inicio.")
    if desde < anio.inicio or hasta > anio.termino:
        raise PeriodoInvalido(
            f"El período debe estar dentro del año escolar {anio}: "
            f"del {anio.inicio:%d-%m-%Y} al {anio.termino:%d-%m-%Y}."
        )
    return Periodo(anio, desde, hasta)


def umbral_de(texto, defecto=UMBRAL):
    """Un umbral entre 1 y 100; cualquier otra cosa usa el de defecto (el del colegio, spec 009)."""
    try:
        valor = int(texto)
    except (TypeError, ValueError):
        return defecto
    return valor if 1 <= valor <= 100 else defecto


# --- Talleres visibles ------------------------------------------------------------------------------------


def talleres_visibles(request, anio):
    """La administradora ve todos los talleres del año; el docente, solo los suyos (FR-006)."""
    talleres = Taller.objects.filter(anio=anio).select_related("docente__usuario").order_by("nombre")
    if not es_admin(request):
        talleres = talleres.filter(docente=request.membresia)
    return talleres


# --- Cálculos ---------------------------------------------------------------------------------------------


def _asistencias(periodo, talleres):
    return Asistencia.objects.filter(
        clase__taller__in=talleres,
        clase__suspendida=False,
        estudiante__bloqueado=False,  # mientras está bloqueado no se trata (spec 008)
        clase__fecha__range=(periodo.desde, periodo.hasta),
    )


def _por_estudiante(periodo, talleres, umbral):
    """Una fila por taller y estudiante, con sus conteos, en orden de apellidos."""
    filas = list(
        _asistencias(periodo, talleres)
        .values(
            "estudiante_id",
            taller_id=F("clase__taller_id"),
            nombres=F("estudiante__nombres"),
            apellidos=F("estudiante__apellidos"),
            curso=F("estudiante__curso"),
            activo=F("estudiante__activo"),
        )
        .annotate(**CONTAR)
        .order_by("apellidos", "nombres")
    )
    activas = set(
        Inscripcion.objects.filter(taller__in=talleres, activa=True).values_list("taller_id", "estudiante_id")
    )
    for fila in filas:
        fila["porcentaje"] = porcentaje(fila["presentes"], fila["total"])
        fila["baja"] = (fila["taller_id"], fila["estudiante_id"]) not in activas
        fila["alerta"] = (
            not fila["baja"]
            and fila["activo"]
            and fila["total"] >= MIN_CLASES
            and fila["porcentaje"] < umbral
        )
    return filas


def _clases_por_taller(periodo, talleres):
    """Clases con asistencia, pendientes de registrar y suspendidas, por taller."""
    con_asistencia = Exists(Asistencia.objects.filter(clase=OuterRef("pk")))
    filas = (
        Clase.objects.filter(taller__in=talleres, fecha__range=(periodo.desde, periodo.hasta))
        .annotate(con_asistencia=con_asistencia)
        .values("taller_id")
        .annotate(
            registradas=Count("pk", filter=Q(con_asistencia=True, suspendida=False)),
            pendientes=Count(
                "pk",
                filter=Q(con_asistencia=False, suspendida=False, fecha__lte=timezone.localdate()),
            ),
            suspendidas=Count("pk", filter=Q(suspendida=True)),
        )
        .order_by()
    )
    return {f["taller_id"]: f for f in filas}


def _totales(filas):
    presentes = sum(f["presentes"] for f in filas)
    total = sum(f["total"] for f in filas)
    return {
        "presentes": presentes,
        "total": total,
        "porcentaje": porcentaje(presentes, total),
        "en_alerta": sum(f["alerta"] for f in filas),
    }


def informe_taller(taller, periodo, umbral=UMBRAL):
    """Cada estudiante del taller en el período (FR-002)."""
    filas = _por_estudiante(periodo, [taller], umbral)
    clases = _clases_por_taller(periodo, [taller]).get(taller.pk, {})
    return {
        "filas": filas,
        "registradas": clases.get("registradas", 0),
        "pendientes": clases.get("pendientes", 0),
        "suspendidas": clases.get("suspendidas", 0),
        **_totales(filas),
    }


def resumen_general(talleres, periodo, umbral=UMBRAL):
    """Cada taller visible en el período, con sus estudiantes (FR-001)."""
    talleres = list(talleres)
    filas = _por_estudiante(periodo, talleres, umbral)
    clases = _clases_por_taller(periodo, talleres)
    resumen = []
    for taller in talleres:
        propias = [f for f in filas if f["taller_id"] == taller.pk]
        conteo = clases.get(taller.pk, {})
        resumen.append(
            {
                "taller": taller,
                "filas": propias,
                "registradas": conteo.get("registradas", 0),
                "pendientes": conteo.get("pendientes", 0),
                "suspendidas": conteo.get("suspendidas", 0),
                **_totales(propias),
            }
        )
    return {"talleres": resumen, **_totales(filas)}


def alertas(talleres, periodo, umbral=UMBRAL):
    """Estudiantes con inscripción activa bajo el umbral, del porcentaje más bajo al más alto (FR-007)."""
    talleres = {t.pk: t for t in talleres}
    filas = [f for f in _por_estudiante(periodo, list(talleres.values()), umbral) if f["alerta"]]
    for fila in filas:
        fila["taller"] = talleres[fila["taller_id"]]
    return sorted(filas, key=lambda f: (f["porcentaje"], f["apellidos"], f["nombres"], f["taller"].nombre))


def asistencia_estudiante(estudiante, umbral=UMBRAL):
    """Asistencia de un estudiante en cada taller y el total por año (FR-005)."""
    por_taller = {
        f["taller_id"]: f
        for f in Asistencia.objects.filter(estudiante=estudiante, clase__suspendida=False)
        .values(taller_id=F("clase__taller_id"), anio_id=F("clase__taller__anio_id"))
        .annotate(**CONTAR)
        .order_by()
    }
    activas = set(estudiante.inscripciones.filter(activa=True).values_list("taller_id", flat=True))
    por_anio = {}
    for taller_id, fila in por_taller.items():
        fila["porcentaje"] = porcentaje(fila["presentes"], fila["total"])
        fila["alerta"] = (
            taller_id in activas
            and estudiante.activo
            and fila["total"] >= MIN_CLASES
            and fila["porcentaje"] < umbral
        )
        anio = por_anio.setdefault(fila["anio_id"], {"presentes": 0, "total": 0})
        anio["presentes"] += fila["presentes"]
        anio["total"] += fila["total"]
    for anio in por_anio.values():
        anio["porcentaje"] = porcentaje(anio["presentes"], anio["total"])
    return por_taller, por_anio
