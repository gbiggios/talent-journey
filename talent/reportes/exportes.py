"""Exportes a Excel y CSV (spec 006, research R7–R11).

Todo valor pasa por `celda`: los textos que Excel interpretaría como fórmula llevan un apóstrofo delante y se
quitan los caracteres de control que harían fallar el archivo. Se arman en memoria y no se guardan.
"""

import csv
import io
import re
from dataclasses import dataclass, field

from django.http import HttpResponse
from django.utils import timezone
from django.utils.http import content_disposition_header
from django.utils.text import slugify
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font

FORMATOS = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv; charset=utf-8",
}
PELIGROSOS = ("=", "+", "-", "@", "\t", "\r")
INVALIDOS_HOJA = re.compile(r"[\[\]:*?/\\]")
LARGO_HOJA = 31
RESERVADOS_HOJA = {"history"}  # Excel no abre un libro con una hoja llamada así
AVISO = "Contiene datos de estudiantes: no lo compartas fuera del colegio."


@dataclass
class Hoja:
    titulo: str
    encabezados: list
    filas: list = field(default_factory=list)


def celda(valor):
    """Valor seguro: números tal cual; textos sin fórmulas ni caracteres de control (FR-009)."""
    if valor is None or (isinstance(valor, int | float) and not isinstance(valor, bool)):
        return valor
    texto = ILLEGAL_CHARACTERS_RE.sub("", str(valor))
    return "'" + texto if texto.startswith(PELIGROSOS) else texto


def nombre_hoja(texto, usados):
    """Nombre de hoja válido para Excel y distinto de los `usados` (minúsculas), que se actualiza (A-47)."""
    base = ILLEGAL_CHARACTERS_RE.sub("", INVALIDOS_HOJA.sub("-", str(texto))).strip(" '")
    base = base[:LARGO_HOJA].strip(" '") or "Taller"
    candidato, n = base, 1
    while candidato.casefold() in usados or candidato.casefold() in RESERVADOS_HOJA:
        n += 1
        sufijo = f" ({n})"
        candidato = base[: LARGO_HOJA - len(sufijo)].rstrip(" '") + sufijo
    usados.add(candidato.casefold())
    return candidato


def libro_xlsx(hojas, acerca):
    """Un `.xlsx` con las hojas de datos y, al final, "Acerca de" con `acerca` (pares etiqueta, valor)."""
    libro = Workbook()
    libro.remove(libro.active)
    usados = set()
    for hoja in [*hojas, Hoja("Acerca de", ["Dato", "Valor"], [*acerca, ("Aviso", AVISO)])]:
        hoja_xlsx = libro.create_sheet(nombre_hoja(hoja.titulo, usados))
        hoja_xlsx.append([celda(e) for e in hoja.encabezados])
        for fila in hoja.filas:
            hoja_xlsx.append([celda(v) for v in fila])
        for c in hoja_xlsx[1]:
            c.font = Font(bold=True)
        hoja_xlsx.freeze_panes = "A2"
        for columna in hoja_xlsx.columns:
            ancho = max(len(str(c.value)) for c in columna if c.value is not None)
            hoja_xlsx.column_dimensions[columna[0].column_letter].width = min(max(ancho + 2, 8), 60)
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def texto_csv(hoja):
    """CSV para Excel en español: UTF-8 con BOM y `;` como separador (research R7)."""
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow([celda(e) for e in hoja.encabezados])
    for fila in hoja.filas:
        escritor.writerow([celda(v) for v in fila])
    return ("﻿" + salida.getvalue()).encode("utf-8")


def nombre_archivo(*partes):
    """Sin nombres de estudiantes: el informe, el taller si aplica y el período."""
    return slugify(" ".join(str(p) for p in partes)) or "informe"


def descarga(contenido, formato, nombre):
    respuesta = HttpResponse(contenido, content_type=FORMATOS[formato])
    respuesta["Content-Disposition"] = content_disposition_header(True, f"{nombre}.{formato}")
    respuesta["Cache-Control"] = "no-store"  # FR-013
    return respuesta


def acerca_de(request, informe, periodo, umbral=None):
    datos = [
        ("Colegio", request.colegio.nombre),
        ("Informe", informe),
        ("Año escolar", str(periodo.anio)),
        ("Período", f"{periodo.desde:%d-%m-%Y} al {periodo.hasta:%d-%m-%Y}"),
    ]
    if umbral is not None:
        datos.append(("Umbral de alerta", f"{umbral} %"))
    datos += [
        ("Generado por", request.user.nombre),
        ("Generado el", f"{timezone.localtime():%d-%m-%Y %H:%M}"),
        ("Cálculo", "Presentes sobre asistencias registradas en clases no suspendidas del período."),
    ]
    return datos
