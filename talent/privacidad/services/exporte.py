"""Exporte completo de los datos de un colegio (plan §7 y §9.1; spec 008, US5; research R6).

Es la devolución al responsable: trae los RUT y correos descifrados. Un JSON por tipo de dato, con referencias
por UUID, y un LÉEME. Se arma en memoria y no se guarda.
"""

import io
import json
import zipfile

from django.utils import timezone

from talent.auditoria.models import Evento
from talent.catalogos.models import AnioEscolar, BloqueHorario, Estudiante, Inscripcion, Sala, Taller
from talent.clases.models import Asistencia, Bitacora, Clase, PeriodoSinClases, Planificacion
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia

# archivo → (consulta, campos). Las consultas pasan por ColegioManager: solo el colegio en contexto.
ARCHIVOS = {
    "salas.json": (lambda: Sala.objects.all(), ["id", "nombre", "activa"]),
    "anios.json": (lambda: AnioEscolar.objects.all(), ["id", "anio", "inicio", "termino", "estado"]),
    "periodos_sin_clases.json": (
        lambda: PeriodoSinClases.objects.all(),
        ["id", "anio_id", "desde", "hasta", "descripcion"],
    ),
    "talleres.json": (
        lambda: Taller.objects.all(),
        ["id", "anio_id", "nombre", "objetivo", "cupo", "sala_id", "docente__usuario__email", "activo"],
    ),
    "bloques_horario.json": (
        lambda: BloqueHorario.objects.all(),
        ["id", "taller_id", "dia", "inicio", "fin"],
    ),
    "estudiantes.json": (
        lambda: Estudiante.objects.all(),
        [
            "id",
            "nombres",
            "apellidos",
            "curso",
            "rut",
            "correo",
            "activo",
            "bloqueado",
            "bloqueo_motivo",
            "anonimizado_en",
            "creado",
        ],
    ),
    "inscripciones.json": (
        lambda: Inscripcion.objects.all(),
        ["id", "estudiante_id", "taller_id", "activa", "alta", "baja"],
    ),
    "clases.json": (
        lambda: Clase.objects.all(),
        ["id", "taller_id", "fecha", "inicio", "fin", "suspendida", "motivo_suspension"],
    ),
    "asistencias.json": (
        lambda: Asistencia.objects.all(),
        ["id", "clase_id", "estudiante_id", "presente", "motivo", "nota", "registrada_por__email"],
    ),
    "bitacoras.json": (lambda: Bitacora.objects.all(), ["id", "clase_id", "texto", "escrita_por__email"]),
    "planificaciones.json": (
        lambda: Planificacion.objects.all(),
        [
            "id",
            "taller_id",
            "mes",
            "habilidades",
            "recursos",
            "actividades",
            "estado",
            "observacion",
            "revisada_por__email",
            "revisada_en",
        ],
    ),
}

LEEME = """Exporte completo de los datos de {colegio}
Generado el {fecha} por {persona}.

Contiene datos personales de estudiantes (niños, niñas y adolescentes): guárdalo en un lugar seguro y no lo
compartas fuera del colegio.

Cada archivo .json es una lista de registros; los campos *_id y *__email enlazan con los demás archivos.

- colegio.json: datos del colegio y su retención.
- personas.json: cuentas con acceso al colegio (nombre, correo, rol).
- salas, anios, periodos_sin_clases, talleres, bloques_horario: la organización de los talleres.
- estudiantes.json: estudiantes con RUT y correo institucional (descifrados).
- inscripciones, clases, asistencias: participación y asistencia (las notas de inasistencia, descifradas).
- bitacoras, planificaciones: registros pedagógicos de los docentes.
- auditoria.json: registro de acciones del colegio (sin datos de estudiantes).
"""


def _lista(consulta, campos):
    return list(consulta.values(*campos))


def exporte_completo(colegio, persona):
    """`(bytes del ZIP, cantidad de registros)`."""
    archivos = {
        "colegio.json": {
            "id": colegio.pk,
            "nombre": colegio.nombre,
            "plan": colegio.plan,
            "retencion_anios": colegio.retencion_anios,
            "fecha_alta": colegio.fecha_alta,
        },
        "personas.json": _lista(
            Membresia.objects.filter(colegio=colegio),
            ["usuario__nombre", "usuario__email", "rol", "activa", "fecha_alta"],
        ),
        "auditoria.json": _lista(
            Evento.objects.filter(colegio=colegio).order_by("fecha"),
            ["fecha", "accion", "actor__email", "recurso_tipo", "recurso_id", "ip", "resultado", "detalle"],
        ),
    }
    with en_colegio(colegio):
        for nombre, (consulta, campos) in ARCHIVOS.items():
            archivos[nombre] = _lista(consulta(), campos)
    registros = sum(len(v) for v in archivos.values() if isinstance(v, list))
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as zip_:
        zip_.writestr(
            "LEEME.txt",
            LEEME.format(
                colegio=colegio.nombre, fecha=f"{timezone.localtime():%d-%m-%Y %H:%M}", persona=persona.nombre
            ),
        )
        for nombre, contenido in archivos.items():
            zip_.writestr(nombre, json.dumps(contenido, ensure_ascii=False, indent=2, default=str))
    return salida.getvalue(), registros
