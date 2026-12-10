"""Importación de una base SQLite de la v1 a un colegio y año (spec 007, US3; research R8–R10).

Todo corre en una transacción: sin `aplicar` se revierte al final y solo queda el resumen. Cada dato llega
con las reglas de la v2 (RUT validado y cifrado, notas y bitácoras cifradas, motivos por categoría); lo que no
se puede traer limpio se informa en los avisos en vez de inventarse.
"""

import re
import sqlite3
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import Path
from urllib.parse import quote

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import (
    AnioEscolar,
    BloqueHorario,
    Estudiante,
    Inscripcion,
    Sala,
    Taller,
    indice_rut,
    normalizar_nombre,
)
from talent.clases.models import LARGO_TEXTO, Asistencia, Bitacora, Clase, Planificacion
from talent.clases.services.asistencia import LARGO_NOTA
from talent.clases.services.textos import TextoIdentifica, revisar
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia
from talent.core import rut as rut_util

ESQUEMA = {
    "sala": {"id_sala", "nombre_sala"},
    "docente": {"id_docente", "nombre", "apellido_paterno", "apellido_materno", "correo"},
    "taller": {"taller_id", "nombre", "horario", "id_sala", "id_docente", "objetivo_general"},
    "estudiantes": {
        "id_estudiante",
        "rut_estudiante",
        "nombre",
        "apellido_paterno",
        "apellido_materno",
        "curso",
        "correo_institucional",
    },
    "estudiante_taller": {"id_taller_estudiante", "id_estudiante", "taller_id"},
    "clase": {"id_clase", "taller_id", "fecha", "comentario_bitacora", "suspendida"},
    "asistencia_estudiante": {"id_clase", "id_estudiante", "presencia", "justificacion"},
    "planificacion": {"id_planificacion", "taller_id", "mes", "habilidades", "recursos", "actividades"},
}
DIAS = {"lunes": 1, "martes": 2, "miercoles": 3, "jueves": 4, "viernes": 5, "sabado": 6}
HORARIO = re.compile(r"^(\w+)\s+(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})$")
MESES = {
    nombre: numero
    for numero, nombre in enumerate(
        "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1
    )
}
MESES["setiembre"] = 9
SALUD = re.compile(r"medic|salud|enferm|doctor|licencia|hospital|dental|certificado|control")
FAMILIAR = re.compile(r"famil|viaje|funeral|duelo|apoderad")
HORARIO_POR_DEFECTO = (time(16, 0), time(17, 0))
LOTE = 1000


class ImportacionInvalida(Exception):
    pass


@dataclass
class Resumen:
    conteos: Counter = field(default_factory=Counter)
    avisos: list = field(default_factory=list)

    def aviso(self, texto):
        self.avisos.append(texto)


def _plano(texto):
    sin_tildes = unicodedata.normalize("NFKD", texto or "")
    return " ".join("".join(c for c in sin_tildes if not unicodedata.combining(c)).casefold().split())


def _limpio(texto, largo):
    return " ".join(str(texto or "").split())[:largo]


# --- Lectura --------------------------------------------------------------------------------------------


def abrir(ruta):
    """Abre la base en solo lectura y comprueba que tenga el esquema de la v1 (FR-011)."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise ImportacionInvalida(f"No existe el archivo {ruta}.")
    try:
        conexion = sqlite3.connect(f"file:{quote(str(ruta.resolve()))}?mode=ro", uri=True)
        conexion.row_factory = sqlite3.Row
        tablas = {fila[0] for fila in conexion.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    except sqlite3.DatabaseError as error:
        raise ImportacionInvalida("El archivo no es una base de datos SQLite.") from error
    for tabla, columnas in ESQUEMA.items():
        presentes = (
            {fila[1] for fila in conexion.execute(f'PRAGMA table_info("{tabla}")')}
            if tabla in tablas
            else set()
        )
        faltan = columnas - presentes
        if faltan:
            conexion.close()
            raise ImportacionInvalida(
                f"No es una base de la v1: a la tabla «{tabla}» le falta {', '.join(sorted(faltan))}."
            )
    return conexion


# Consultas fijas: nada de la base de origen se usa para armar SQL.
CONSULTAS = {
    "sala": 'SELECT * FROM "sala" ORDER BY id_sala',
    "docente": 'SELECT * FROM "docente" ORDER BY id_docente',
    "taller": 'SELECT * FROM "taller" ORDER BY taller_id',
    "estudiantes": 'SELECT * FROM "estudiantes" ORDER BY id_estudiante',
    "estudiante_taller": 'SELECT * FROM "estudiante_taller" ORDER BY id_taller_estudiante',
    "clase": 'SELECT * FROM "clase" ORDER BY id_clase',
    "asistencia_estudiante": 'SELECT * FROM "asistencia_estudiante" ORDER BY id_clase, id_estudiante',
    "planificacion": 'SELECT * FROM "planificacion" ORDER BY taller_id, id_planificacion',
}


def _filas(conexion, tabla):
    return conexion.execute(CONSULTAS[tabla]).fetchall()


def bloque_de(horario):
    """'Lunes 17:00-18:00' → (1, 17:00, 18:00); None si no se entiende."""
    coincidencia = HORARIO.match(_plano(horario))
    if not coincidencia:
        return None
    dia, h1, m1, h2, m2 = coincidencia.groups()
    try:
        inicio, fin = time(int(h1), int(m1)), time(int(h2), int(m2))
    except ValueError:
        return None
    if dia not in DIAS or inicio >= fin:
        return None
    return DIAS[dia], inicio, fin


def motivo_de(justificacion):
    texto = _plano(justificacion)
    if not texto:
        return Asistencia.Motivo.SIN_INFORMAR
    if SALUD.search(texto):
        return Asistencia.Motivo.SALUD
    if FAMILIAR.search(texto):
        return Asistencia.Motivo.FAMILIAR
    return Asistencia.Motivo.OTRO


def _fecha(valor):
    if isinstance(valor, date):
        return valor
    return date.fromisoformat(str(valor)[:10])


# --- Importación ----------------------------------------------------------------------------------------


def importar(conexion, colegio, anio, inicio, termino, aplicar=False):
    resumen = Resumen()
    with en_colegio(colegio), transaction.atomic():
        anio_escolar = _anio(anio, inicio, termino, resumen)
        salas = _salas(conexion, resumen)
        docentes = _docentes(conexion, colegio, resumen)
        talleres, horarios = _talleres(conexion, anio_escolar, salas, docentes, resumen)
        estudiantes = _estudiantes(conexion, colegio, resumen)
        _inscripciones(conexion, colegio, anio_escolar, talleres, estudiantes, resumen)
        clases = _clases(conexion, colegio, anio_escolar, talleres, horarios, resumen)
        _asistencias(conexion, colegio, clases, estudiantes, resumen)
        _planificaciones(conexion, colegio, talleres, resumen)
        if aplicar:
            registrar_evento(
                Evento.Accion.IMPORTACION_V1,
                colegio=colegio,
                recurso=anio_escolar,
                detalle={"anio": anio, **resumen.conteos, "avisos": len(resumen.avisos)},
            )
        else:
            transaction.set_rollback(True)
    return resumen


def _anio(numero, inicio, termino, resumen):
    anio = AnioEscolar.objects.filter(anio=numero).first()
    if anio is not None:
        if anio.talleres.exists():
            raise ImportacionInvalida(
                f"El año {numero} ya tiene talleres en este colegio: la importación es para un año vacío."
            )
        return anio
    resumen.conteos["anio_creado"] = 1
    return AnioEscolar.objects.create(
        anio=numero, inicio=inicio, termino=termino, estado=AnioEscolar.Estado.CERRADO
    )


def _salas(conexion, resumen):
    existentes = {s.nombre_normalizado: s for s in Sala.objects.all()}
    salas = {}
    for fila in _filas(conexion, "sala"):
        nombre = _limpio(fila["nombre_sala"], 80) or f"Sala {fila['id_sala']}"
        sala = existentes.get(normalizar_nombre(nombre))
        if sala is None:
            sala = existentes[normalizar_nombre(nombre)] = Sala.objects.create(nombre=nombre)
            resumen.conteos["salas"] += 1
        salas[fila["id_sala"]] = sala
    return salas


def _docentes(conexion, colegio, resumen):
    """Cuenta sin clave + membresía de docente. RUT, teléfono y claves de la v1 no se importan (FR-012)."""
    Usuario = get_user_model()
    docentes = {}
    for fila in _filas(conexion, "docente"):
        correo = (fila["correo"] or "").strip().lower()
        try:
            validate_email(correo)
        except ValidationError as error:
            raise ImportacionInvalida(
                f"El docente {fila['id_docente']} de la v1 no tiene un correo válido: corrígelo en la base "
                "antes de importar (es con lo que entrará a la v2)."
            ) from error
        usuario = Usuario.objects.filter(email=correo).first()
        if usuario is None:
            nombre = _limpio(f"{fila['nombre']} {fila['apellido_paterno']}", 150)
            usuario = Usuario.objects.create_user(email=correo, nombre=nombre, password=None)
            resumen.conteos["docentes_nuevos"] += 1
        membresia, creada = Membresia.objects.get_or_create(
            usuario=usuario, colegio=colegio, defaults={"rol": Membresia.Rol.DOCENTE}
        )
        resumen.conteos["docentes"] += 1
        resumen.conteos["membresias_nuevas"] += creada
        docentes[fila["id_docente"]] = membresia
    return docentes


def _talleres(conexion, anio, salas, docentes, resumen):
    """`({id de la v1: Taller}, {pk del taller: (inicio, fin)})`: el horario de sus clases."""
    talleres, horarios, usados = {}, {}, set()
    for fila in _filas(conexion, "taller"):
        base = _limpio(fila["nombre"], 95) or f"Taller {fila['taller_id']}"
        nombre, n = base, 1
        while normalizar_nombre(nombre) in usados:
            n += 1
            nombre = f"{base} ({n})"
        if n > 1:
            resumen.aviso(f"Taller «{base}» repetido: el {n}.º se llama «{nombre}».")
        usados.add(normalizar_nombre(nombre))
        if fila["id_sala"] not in salas or fila["id_docente"] not in docentes:
            resumen.aviso(f"Taller «{base}» sin sala o docente en la v1: no se importa.")
            continue
        taller = Taller.objects.create(
            anio=anio,
            nombre=nombre,
            objetivo=_limpio(fila["objetivo_general"], 1000) or "Sin objetivo registrado en la v1.",
            sala=salas[fila["id_sala"]],
            docente=docentes[fila["id_docente"]],
        )
        bloque = bloque_de(fila["horario"])
        if bloque:
            BloqueHorario.objects.create(taller=taller, dia=bloque[0], inicio=bloque[1], fin=bloque[2])
        else:
            resumen.aviso(f"Taller «{nombre}»: horario «{fila['horario']}» no se entiende; queda sin bloque.")
        horarios[taller.pk] = bloque[1:] if bloque else HORARIO_POR_DEFECTO
        talleres[fila["taller_id"]] = taller
        resumen.conteos["talleres"] += 1
    return talleres, horarios


def _estudiantes(conexion, colegio, resumen):
    estudiantes = {}
    for fila in _filas(conexion, "estudiantes"):
        try:
            rut = rut_util.normalizar(fila["rut_estudiante"] or "")
        except rut_util.RutInvalido:
            rut = None
            resumen.conteos["ruts_invalidos"] += 1
        existente = Estudiante.objects.filter(rut_indice=indice_rut(colegio.pk, rut)).first() if rut else None
        if existente:
            estudiantes[fila["id_estudiante"]] = existente
            resumen.conteos["estudiantes_reutilizados"] += 1
            continue
        correo = (fila["correo_institucional"] or "").strip().lower() or None
        if correo:
            try:
                validate_email(correo)
            except ValidationError:
                correo = None
                resumen.conteos["correos_invalidos"] += 1
        apellidos = " ".join(p for p in (fila["apellido_paterno"], fila["apellido_materno"]) if p)
        estudiantes[fila["id_estudiante"]] = Estudiante.objects.create(
            nombres=_limpio(fila["nombre"], 80) or "Sin nombre",
            apellidos=_limpio(apellidos, 80) or "Sin apellido",
            curso=_limpio(fila["curso"], 30) or "Sin curso",
            rut=rut,
            correo=correo,
        )
        resumen.conteos["estudiantes"] += 1
    return estudiantes


def _inscripciones(conexion, colegio, anio, talleres, estudiantes, resumen):
    alta = timezone.make_aware(datetime.combine(anio.inicio, time(9, 0)))
    pares = {
        (fila["taller_id"], fila["id_estudiante"])
        for fila in _filas(conexion, "estudiante_taller")
        if fila["taller_id"] in talleres and fila["id_estudiante"] in estudiantes
    }
    Inscripcion.objects.bulk_create(
        [
            Inscripcion(colegio=colegio, taller=talleres[t], estudiante=estudiantes[e], alta=alta)
            for t, e in sorted(pares)
        ]
    )
    resumen.conteos["inscripciones"] = len(pares)


def _clases(conexion, colegio, anio, talleres, horarios, resumen):
    """`{id_clase de la v1: Clase}`; dos clases del mismo taller el mismo día quedan en una."""
    clases, por_dia, bitacoras, fuera = {}, {}, [], 0
    for fila in _filas(conexion, "clase"):
        taller = talleres.get(fila["taller_id"])
        if taller is None:
            continue
        fecha = _fecha(fila["fecha"])
        clave = (taller.pk, fecha)
        if clave in por_dia:
            clases[fila["id_clase"]] = por_dia[clave]
            resumen.conteos["clases_duplicadas"] += 1
            continue
        fuera += not anio.inicio <= fecha <= anio.termino
        inicio, fin = horarios[taller.pk]
        suspendida = bool(fila["suspendida"])
        clase = Clase(
            colegio=colegio,
            taller=taller,
            fecha=fecha,
            inicio=inicio,
            fin=fin,
            suspendida=suspendida,
            motivo_suspension=Clase.Motivo.OTRO if suspendida else "",
        )
        clases[fila["id_clase"]] = por_dia[clave] = clase
        texto = (fila["comentario_bitacora"] or "").strip()
        if texto:
            bitacoras.append((clase, texto[:LARGO_TEXTO]))
    Clase.objects.bulk_create(por_dia.values(), batch_size=LOTE)
    resumen.conteos["clases"] = len(por_dia)
    if fuera:
        resumen.aviso(f"{fuera} clases tienen fecha fuera del año escolar indicado.")
    _bitacoras(colegio, bitacoras, resumen)
    return clases


def _bitacoras(colegio, bitacoras, resumen):
    """Cifradas; las que nombran a un inscrito se cuentan para revisarlas (control de la spec 005)."""
    nuevas = []
    for clase, texto in bitacoras:
        try:
            revisar(clase.taller, texto=texto)
        except TextoIdentifica:
            resumen.conteos["bitacoras_a_revisar"] += 1
        nuevas.append(
            Bitacora(colegio=colegio, clase=clase, texto=texto, escrita_por=clase.taller.docente.usuario)
        )
    Bitacora.objects.bulk_create(nuevas, batch_size=LOTE)
    resumen.conteos["bitacoras"] = len(nuevas)


def _asistencias(conexion, colegio, clases, estudiantes, resumen):
    nuevas, vistas = [], set()
    for fila in _filas(conexion, "asistencia_estudiante"):
        clase, estudiante = clases.get(fila["id_clase"]), estudiantes.get(fila["id_estudiante"])
        if clase is None or estudiante is None or (clase.pk, estudiante.pk) in vistas:
            resumen.conteos["asistencias_omitidas"] += 1
            continue
        vistas.add((clase.pk, estudiante.pk))
        presente = bool(fila["presencia"])
        justificacion = (fila["justificacion"] or "").strip()
        nuevas.append(
            Asistencia(
                colegio=colegio,
                clase=clase,
                estudiante=estudiante,
                presente=presente,
                motivo="" if presente else motivo_de(justificacion),
                nota=None if presente or not justificacion else justificacion[:LARGO_NOTA],
                registrada_por=clase.taller.docente.usuario,
            )
        )
    Asistencia.objects.bulk_create(nuevas, batch_size=LOTE)
    resumen.conteos["asistencias"] = len(nuevas)


def _planificaciones(conexion, colegio, talleres, resumen):
    """En borrador: la v1 no tenía revisión y su estado de ejecución se descarta (D37)."""
    nuevas, vistas = [], set()
    for fila in _filas(conexion, "planificacion"):
        taller = talleres.get(fila["taller_id"])
        mes = MESES.get(_plano(fila["mes"]))
        if taller is None:
            continue
        if mes is None:
            resumen.aviso(
                f"Planificación de «{taller.nombre}» con mes «{fila['mes']}» que no se entiende: se omite."
            )
            continue
        if (taller.pk, mes) in vistas:
            resumen.aviso(
                f"Planificación repetida de «{taller.nombre}» en {fila['mes']}: se importa la primera."
            )
            continue
        vistas.add((taller.pk, mes))
        nuevas.append(
            Planificacion(
                colegio=colegio,
                taller=taller,
                mes=mes,
                habilidades=(fila["habilidades"] or "")[:LARGO_TEXTO],
                recursos=(fila["recursos"] or "")[:LARGO_TEXTO],
                actividades=(fila["actividades"] or "")[:LARGO_TEXTO],
            )
        )
    Planificacion.objects.bulk_create(nuevas)
    resumen.conteos["planificaciones"] = len(nuevas)
