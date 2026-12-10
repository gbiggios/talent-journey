"""Derechos de los titulares sobre un estudiante (spec 008, US1–US3; research R2–R4).

Acceso y portabilidad (descargar sus datos), bloqueo y supresión por anonimización. La corrección es la
edición de la ficha (spec 003).
"""

import json

from django.db import transaction
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import Estudiante, Taller
from talent.catalogos.services.talleres import Rechazo
from talent.clases.models import Asistencia, Bitacora, Planificacion
from talent.clases.services.textos import normalizar
from talent.core import rut as rut_util
from talent.reportes import exportes

ANONIMO = {"nombres": "Estudiante", "apellidos": "anonimizado", "curso": "—"}


def exigir_no_anonimizado(estudiante):
    if estudiante.anonimizado:
        raise Rechazo("Este estudiante fue anonimizado: ya no tiene datos personales que tratar.")


def _fecha(valor):
    return timezone.localtime(valor).strftime("%d-%m-%Y %H:%M") if valor else ""


# --- Acceso y portabilidad --------------------------------------------------------------------------------


def datos(estudiante):
    """Todo lo que el colegio tiene del estudiante (FR-001)."""
    inscripciones = estudiante.inscripciones.select_related("taller__anio").order_by(
        "taller__anio__anio", "alta"
    )
    asistencias = (
        Asistencia.objects.filter(estudiante=estudiante)
        .select_related("clase__taller")
        .order_by("clase__fecha", "clase__inicio")
    )
    return {
        "estudiante": {
            "id": str(estudiante.pk),
            "nombres": estudiante.nombres,
            "apellidos": estudiante.apellidos,
            "curso": estudiante.curso,
            "rut": rut_util.formatear(estudiante.rut) if estudiante.rut else None,
            "correo_institucional": estudiante.correo,
            "activo": estudiante.activo,
            "bloqueado": estudiante.bloqueado,
            "motivo_bloqueo": estudiante.get_bloqueo_motivo_display() if estudiante.bloqueado else None,
            "registrado": _fecha(estudiante.creado),
        },
        "inscripciones": [
            {
                "anio": i.taller.anio.anio,
                "taller": i.taller.nombre,
                "alta": _fecha(i.alta),
                "baja": _fecha(i.baja),
                "activa": i.activa,
            }
            for i in inscripciones
        ],
        "asistencias": [
            {
                "fecha": a.clase.fecha.strftime("%d-%m-%Y"),
                "taller": a.clase.taller.nombre,
                "clase_suspendida": a.clase.suspendida,
                "presente": a.presente,
                "motivo": a.get_motivo_display() if not a.presente else "",
                "nota": a.nota or "",
            }
            for a in asistencias
        ],
    }


def _libro(request, contenido):
    persona = contenido["estudiante"]
    hojas = [
        exportes.Hoja(
            "Datos",
            ["Dato", "Valor"],
            [
                ["Nombres", persona["nombres"]],
                ["Apellidos", persona["apellidos"]],
                ["Curso", persona["curso"]],
                ["RUT", persona["rut"] or ""],
                ["Correo institucional", persona["correo_institucional"] or ""],
                ["Activo", "Sí" if persona["activo"] else "No"],
                ["Bloqueado", persona["motivo_bloqueo"] or "No"],
                ["Registrado el", persona["registrado"]],
            ],
        ),
        exportes.Hoja(
            "Talleres",
            ["Año", "Taller", "Alta", "Baja", "Inscripción"],
            [
                [i["anio"], i["taller"], i["alta"], i["baja"], "Activa" if i["activa"] else "Baja"]
                for i in contenido["inscripciones"]
            ],
        ),
        exportes.Hoja(
            "Asistencia",
            ["Fecha", "Taller", "Asistencia", "Motivo", "Nota", "Clase suspendida"],
            [
                [
                    a["fecha"],
                    a["taller"],
                    "Presente" if a["presente"] else "Ausente",
                    a["motivo"],
                    a["nota"],
                    "Sí" if a["clase_suspendida"] else "",
                ]
                for a in contenido["asistencias"]
            ],
        ),
    ]
    acerca = [
        ("Colegio", request.colegio.nombre),
        ("Informe", "Datos personales de un estudiante (acceso y portabilidad)"),
        ("Generado por", request.user.nombre),
        ("Generado el", _fecha(timezone.now())),
    ]
    return exportes.libro_xlsx(hojas, acerca)


def exportar(request, estudiante, formato):
    exigir_no_anonimizado(estudiante)
    contenido = datos(estudiante)
    if formato == "json":
        archivo = json.dumps(contenido, ensure_ascii=False, indent=2).encode("utf-8")
        tipo = "application/json"
    else:
        archivo, tipo = _libro(request, contenido), exportes.FORMATOS["xlsx"]
    registrar_evento(
        Evento.Accion.DATOS_TITULAR_EXPORTADOS,
        request=request,
        recurso=estudiante,
        detalle={
            "formato": formato,
            "inscripciones": len(contenido["inscripciones"]),
            "asistencias": len(contenido["asistencias"]),
        },
    )
    return archivo, tipo


# --- Bloqueo ----------------------------------------------------------------------------------------------


def bloquear(request, estudiante, motivo):
    """Devuelve False si ya estaba bloqueado."""
    exigir_no_anonimizado(estudiante)
    if estudiante.bloqueado:
        return False
    estudiante.bloqueado, estudiante.bloqueo_motivo, estudiante.bloqueado_en = True, motivo, timezone.now()
    estudiante.save(update_fields=["bloqueado", "bloqueo_motivo", "bloqueado_en", "modificado"])
    registrar_evento(
        Evento.Accion.ESTUDIANTE_BLOQUEADO, request=request, recurso=estudiante, detalle={"motivo": motivo}
    )
    return True


def desbloquear(request, estudiante):
    if not estudiante.bloqueado:
        return False
    estudiante.bloqueado, estudiante.bloqueo_motivo, estudiante.bloqueado_en = False, "", None
    estudiante.save(update_fields=["bloqueado", "bloqueo_motivo", "bloqueado_en", "modificado"])
    registrar_evento(Evento.Accion.ESTUDIANTE_DESBLOQUEADO, request=request, recurso=estudiante)
    return True


# --- Anonimización ----------------------------------------------------------------------------------------


def menciones(estudiante):
    """Bitácoras y planificaciones de sus talleres que lo nombran (nombre y primer apellido, R4)."""
    if not estudiante.nombres or not estudiante.apellidos:
        return []
    buscado = normalizar(f"{estudiante.nombres.split()[0]} {estudiante.apellidos.split()[0]}")
    talleres = Taller.objects.filter(inscripciones__estudiante=estudiante).distinct()
    encontradas = [
        ("bitacora", b)
        for b in Bitacora.objects.filter(clase__taller__in=talleres).select_related("clase__taller")
        if buscado in normalizar(b.texto)
    ]
    encontradas += [
        ("planificacion", p)
        for p in Planificacion.objects.filter(taller__in=talleres).select_related("taller")
        if buscado in normalizar(f"{p.habilidades} {p.recursos} {p.actividades}")
    ]
    return encontradas


def borrar_identidad(estudiante):
    """Lo irreversible de la anonimización (R2); lo usan la supresión y la retención. Devuelve conteos."""
    ahora = timezone.now()
    bajas = estudiante.inscripciones.filter(activa=True).update(activa=False, baja=ahora, modificado=ahora)
    notas = Asistencia.objects.filter(estudiante=estudiante, nota__isnull=False).update(nota=None)
    for campo, valor in ANONIMO.items():
        setattr(estudiante, campo, valor)
    estudiante.rut = estudiante.correo = None
    estudiante.activo = estudiante.bloqueado = False
    estudiante.bloqueo_motivo, estudiante.bloqueado_en, estudiante.anonimizado_en = "", None, ahora
    estudiante.save()
    return {"inscripciones_dadas_de_baja": bajas, "notas_borradas": notas}


@transaction.atomic
def anonimizar(request, estudiante):
    estudiante = Estudiante.objects.select_for_update().get(pk=estudiante.pk)
    exigir_no_anonimizado(estudiante)
    conteos = borrar_identidad(estudiante)
    registrar_evento(
        Evento.Accion.ESTUDIANTE_ANONIMIZADO, request=request, recurso=estudiante, detalle=conteos
    )
    return conteos
