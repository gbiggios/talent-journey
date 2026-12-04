"""Asistencia: nómina vigente, pasar lista y porcentajes (spec 004, US2 y US4; research R4, R5 y R7)."""

from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import Estudiante, Inscripcion
from talent.catalogos.services.anios import exigir_editable
from talent.catalogos.services.talleres import Rechazo

from ..models import Asistencia, Clase

LARGO_NOTA = 200
MOTIVOS = {valor for valor, _ in Asistencia.Motivo.choices}


def nomina(clase):
    """Inscritos a la fecha de la clase (activos) más quien ya tiene asistencia en ella (FR-009)."""
    vigentes = (
        Inscripcion.objects.filter(taller=clase.taller_id, alta__date__lte=clase.fecha)
        .filter(Q(baja__isnull=True) | Q(baja__date__gt=clase.fecha))
        .values("estudiante_id")
    )
    registrados = Asistencia.objects.filter(clase=clase).values("estudiante_id")
    return Estudiante.objects.filter(Q(pk__in=vigentes, activo=True) | Q(pk__in=registrados)).order_by(
        "apellidos", "nombres"
    )


def validar_registrable(clase):
    exigir_editable(clase.taller.anio)
    if clase.suspendida:
        raise Rechazo("La clase está suspendida: no se registra asistencia ni bitácora.")
    if clase.fecha > timezone.localdate():
        raise Rechazo(f"La clase es del {clase.fecha:%d-%m-%Y}: se podrá registrar desde ese día.")


def _normalizar(estudiante, marca):
    if marca["presente"]:
        return True, "", None
    motivo = marca.get("motivo") if marca.get("motivo") in MOTIVOS else Asistencia.Motivo.SIN_INFORMAR
    nota = (marca.get("nota") or "").strip() or None
    if nota and len(nota) > LARGO_NOTA:
        raise Rechazo(f"La nota de {estudiante} supera los {LARGO_NOTA} caracteres.")
    return False, motivo, nota


@transaction.atomic
def guardar(request, clase, marcas):
    """`marcas`: {uuid del estudiante: {"presente": bool, "motivo": str, "nota": str}}.

    Solo se escriben las filas que cambian (A-07) y se ignoran los estudiantes fuera de la nómina.
    """
    clase = Clase.objects.select_for_update().select_related("taller__anio").get(pk=clase.pk)
    validar_registrable(clase)
    estudiantes = {str(e.pk): e for e in nomina(clase)}
    existentes = {str(a.estudiante_id): a for a in clase.asistencias.all()}
    primera_vez = not existentes
    valores = {
        eid: _normalizar(estudiantes[eid], marca) for eid, marca in marcas.items() if eid in estudiantes
    }
    creadas, cambiados = 0, []
    for eid, (presente, motivo, nota) in valores.items():
        actual = existentes.get(eid)
        if actual is None:
            Asistencia.objects.create(
                clase=clase,
                estudiante=estudiantes[eid],
                presente=presente,
                motivo=motivo,
                nota=nota,
                registrada_por=request.user,
            )
            creadas += 1
            if not primera_vez:
                cambiados.append(eid)
        elif (actual.presente, actual.motivo, actual.nota or None) != (presente, motivo, nota):
            actual.presente, actual.motivo, actual.nota, actual.registrada_por = (
                presente,
                motivo,
                nota,
                request.user,
            )
            actual.save()
            cambiados.append(eid)
    if primera_vez and creadas:
        registrar_evento(
            Evento.Accion.ASISTENCIA_REGISTRADA,
            request=request,
            recurso=clase,
            detalle={"registrados": creadas},
        )
    elif cambiados:
        # Solo UUID y cantidades: nunca nombres, motivos ni notas (FR-018).
        registrar_evento(
            Evento.Accion.ASISTENCIA_MODIFICADA,
            request=request,
            recurso=clase,
            detalle={"cambios": len(cambiados), "estudiantes": cambiados},
        )
    return {"registrados": creadas if primera_vez else 0, "cambios": len(cambiados)}


def porcentaje(presentes, total):
    return round(100 * presentes / total) if total else None


def resumen_taller(taller):
    """Presentes sobre asistencias registradas en clases no suspendidas (FR-014, FR-015)."""
    base = Asistencia.objects.filter(clase__taller=taller, clase__suspendida=False)
    contar = {"presentes": Count("pk", filter=Q(presente=True)), "total": Count("pk")}
    filas = list(
        base.values("estudiante_id", "estudiante__nombres", "estudiante__apellidos", "estudiante__curso")
        .annotate(**contar)
        .order_by("estudiante__apellidos", "estudiante__nombres")
    )
    for fila in filas:
        fila["porcentaje"] = porcentaje(fila["presentes"], fila["total"])
    total = base.aggregate(**contar)
    pendientes = Clase.objects.filter(
        taller=taller, suspendida=False, fecha__lte=timezone.localdate(), asistencias__isnull=True
    ).count()
    return {
        "filas": filas,
        "porcentaje": porcentaje(total["presentes"], total["total"]),
        "registradas": Clase.objects.filter(taller=taller, asistencias__isnull=False).distinct().count(),
        "pendientes": pendientes,
    }
