"""Carga de estudiantes desde Excel (spec 007, US1 y US2; research R2, R5, R6 y R7).

Dos pasos: `revisar` lee el archivo en memoria y decide qué pasa con cada fila; `aplicar` recibe las filas
aplicables desde un token cifrado (nada se guarda en el servidor entre los pasos), las vuelve a validar
contra la base y las guarda una por una, para que una fila que falla no impida las demás.
"""

import io
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from openpyxl import Workbook
from openpyxl.styles import Font

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.colegios.contexto import requerir_colegio_actual
from talent.core import rut as rut_util
from talent.core.cifrado import DatoIlegible, cifrar, descifrar
from talent.core.planillas import MAX_FILAS, PlanillaInvalida, leer_filas

from ..models import Estudiante, indice_rut
from . import limites

PROPOSITO = "carga_estudiantes"
VIGENCIA = 30 * 60
LARGOS = {"nombres": 80, "apellidos": 80, "curso": 30}
ENCABEZADOS_PLANTILLA = ["Nombres", "Apellidos", "Curso", "RUT", "Correo institucional"]
# Encabezado normalizado → campo. Incluye la planilla de la v1 (apellido paterno y materno por separado).
SINONIMOS = {
    "nombres": "nombres",
    "nombre": "nombres",
    "apellidos": "apellidos",
    "apellido": "apellidos",
    "apellidopaterno": "paterno",
    "paterno": "paterno",
    "apellidomaterno": "materno",
    "materno": "materno",
    "curso": "curso",
    "rut": "rut",
    "rutestudiante": "rut",
    "correo": "correo",
    "correoinstitucional": "correo",
    "correoelectronico": "correo",
    "email": "correo",
}
CREAR, ACTUALIZAR, SIN_CAMBIOS, OMITIR = "crear", "actualizar", "sin_cambios", "omitir"


class ArchivoRechazado(Exception):
    """El archivo completo no se puede procesar (formato, tamaño o columnas)."""


class ConfirmacionInvalida(Exception):
    def __str__(self):
        return "La revisión venció o no es válida: vuelve a subir el archivo."


@dataclass
class Fila:
    fila: int
    nombres: str
    apellidos: str
    curso: str
    rut: str | None = None
    correo: str | None = None
    accion: str | None = None
    motivo: str = ""
    estudiante: str | None = None
    cambios: list = field(default_factory=list)

    @property
    def rut_formateado(self):
        return rut_util.formatear(self.rut) if self.rut else ""


def _sin_tildes(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)).casefold()


def clave_encabezado(texto):
    return re.sub(r"[^a-z0-9]", "", _sin_tildes(texto))


def clave_nombre(nombres, apellidos):
    return " ".join(_sin_tildes(f"{nombres} {apellidos}").split())


# --- Columnas ---------------------------------------------------------------------------------------------


def mapear_columnas(encabezados):
    """`({campo: índice}, [encabezados ignorados])`. Rechaza el archivo si falta una columna obligatoria."""
    indices, ignoradas = {}, []
    for i, encabezado in enumerate(encabezados):
        campo = SINONIMOS.get(clave_encabezado(encabezado))
        if campo and campo not in indices:
            indices[campo] = i
        elif encabezado:
            ignoradas.append(encabezado)
    faltan = [
        nombre
        for nombre, presente in (
            ("Nombres", "nombres" in indices),
            ("Apellidos", "apellidos" in indices or "paterno" in indices),
            ("Curso", "curso" in indices),
        )
        if not presente
    ]
    if faltan:
        raise ArchivoRechazado(
            f"Faltan columnas obligatorias: {', '.join(faltan)}. Usa la plantilla o revisa los encabezados."
        )
    return indices, ignoradas


def _celda(textos, indices, campo):
    i = indices.get(campo)
    return textos[i] if i is not None and i < len(textos) else ""


def _validar(numero, textos, indices):
    apellidos = _celda(textos, indices, "apellidos") or " ".join(
        p for p in (_celda(textos, indices, "paterno"), _celda(textos, indices, "materno")) if p
    )
    fila = Fila(
        fila=numero,
        nombres=_celda(textos, indices, "nombres"),
        apellidos=apellidos,
        curso=_celda(textos, indices, "curso"),
    )
    errores = [f"falta {campo}" for campo in ("nombres", "apellidos", "curso") if not getattr(fila, campo)]
    errores += [
        f"{campo} supera {largo} caracteres"
        for campo, largo in LARGOS.items()
        if len(getattr(fila, campo)) > largo
    ]
    rut = _celda(textos, indices, "rut")
    if rut and "-" not in rut:  # un número suelto puede ser un RUT sin dígito verificador: no se adivina
        errores.append("el RUT debe llevar guion y dígito verificador (12345678-5)")
    elif rut:
        try:
            fila.rut = rut_util.normalizar(rut)
        except rut_util.RutInvalido as error:
            errores.append(str(error).rstrip(".").replace("El ", "el ", 1))
    correo = _celda(textos, indices, "correo").lower()
    if correo:
        try:
            validate_email(correo)
            fila.correo = correo
        except ValidationError:
            errores.append("el correo no es válido")
    if errores:
        motivo = "; ".join(errores)
        fila.accion, fila.motivo = OMITIR, motivo[0].upper() + motivo[1:] + "."
    return fila


# --- Qué pasa con cada fila -------------------------------------------------------------------------------


def _planear(filas):
    """Decide la acción de cada fila aún sin acción, contra la base y contra las filas anteriores (R6)."""
    colegio = requerir_colegio_actual()
    pendientes = [f for f in filas if f.accion is None]
    indices = {f.rut: indice_rut(colegio.pk, f.rut) for f in pendientes if f.rut}
    por_rut = {e.rut_indice: e for e in Estudiante.objects.filter(rut_indice__in=indices.values())}
    sin_rut = {}
    for estudiante in Estudiante.objects.filter(rut_indice__isnull=True):
        sin_rut.setdefault(clave_nombre(estudiante.nombres, estudiante.apellidos), []).append(estudiante)
    nombres_con_rut = {
        clave_nombre(n, a)
        for n, a in Estudiante.objects.filter(rut_indice__isnull=False).values_list("nombres", "apellidos")
    }
    vistos_rut, vistos_nombre = {}, {}
    for fila in pendientes:
        nombre = clave_nombre(fila.nombres, fila.apellidos)
        if fila.rut and fila.rut in vistos_rut:
            fila.accion, fila.motivo = OMITIR, f"El RUT se repite en la fila {vistos_rut[fila.rut]}."
        elif not fila.rut and nombre in vistos_nombre:
            fila.accion, fila.motivo = (
                OMITIR,
                f"Se repite en la fila {vistos_nombre[nombre]}; agrega el RUT si son distintas personas.",
            )
        elif fila.rut and indices[fila.rut] in por_rut:
            _comparar(fila, por_rut[indices[fila.rut]])
        elif fila.rut and len(sin_rut.get(nombre, [])) == 1:
            _comparar(fila, sin_rut[nombre][0])  # el mismo estudiante, cargado antes sin RUT: se le agrega
        elif not fila.rut and (nombre in sin_rut or nombre in nombres_con_rut):
            fila.accion, fila.motivo = (
                OMITIR,
                "Ya existe un estudiante con ese nombre: agrega el RUT para actualizarlo.",
            )
        else:
            fila.accion = CREAR
        if fila.rut:
            vistos_rut.setdefault(fila.rut, fila.fila)
        vistos_nombre.setdefault(nombre, fila.fila)
    return filas


def _limitar(filas):
    """Las altas y reactivaciones que exceden el cupo del plan se omiten, en orden (spec 009)."""
    cupo = limites.cupo_estudiantes()
    for fila in filas:
        if fila.accion == CREAR or (fila.accion == ACTUALIZAR and "activo" in fila.cambios):
            if cupo > 0:
                cupo -= 1
            else:
                fila.accion, fila.motivo = OMITIR, "Se alcanzó el límite de estudiantes activos del plan."
    return filas


def _comparar(fila, estudiante):
    fila.estudiante = str(estudiante.pk)
    if estudiante.bloqueado:
        fila.accion, fila.motivo = OMITIR, "El estudiante tiene sus datos bloqueados."
        return
    nuevos = {"nombres": fila.nombres, "apellidos": fila.apellidos, "curso": fila.curso, "rut": fila.rut}
    if fila.correo:  # una celda vacía no borra el correo registrado
        nuevos["correo"] = fila.correo
    fila.cambios = [campo for campo, valor in nuevos.items() if getattr(estudiante, campo) != valor]
    if not estudiante.activo:
        fila.cambios.append("activo")
    fila.accion = ACTUALIZAR if fila.cambios else SIN_CAMBIOS


def revisar(contenido):
    try:
        encabezados, crudas = leer_filas(contenido)
    except PlanillaInvalida as error:
        raise ArchivoRechazado(str(error)) from error
    indices, ignoradas = mapear_columnas(encabezados)
    filas = _limitar(_planear([_validar(numero, textos, indices) for numero, textos in crudas]))
    if not filas:
        raise ArchivoRechazado("El archivo no tiene filas de estudiantes bajo los encabezados.")
    return {"filas": filas, "ignoradas": ignoradas, **_conteos(filas)}


def _conteos(filas):
    return {
        accion: sum(f.accion == accion for f in filas) for accion in (CREAR, ACTUALIZAR, SIN_CAMBIOS, OMITIR)
    }


# --- Confirmación -----------------------------------------------------------------------------------------


def token(request, resultado):
    """Las filas aplicables, cifradas y atadas al colegio, al usuario y al propósito (R2)."""
    datos = {
        "proposito": PROPOSITO,
        "colegio": str(requerir_colegio_actual().pk),
        "usuario": str(request.user.pk),
        "omitidas": resultado[OMITIR],
        "filas": [
            {
                k: v
                for k, v in asdict(f).items()
                if k in ("fila", "nombres", "apellidos", "curso", "rut", "correo")
            }
            for f in resultado["filas"]
            if f.accion in (CREAR, ACTUALIZAR)
        ],
    }
    return cifrar(json.dumps(datos))


def _leer_token(request, texto):
    try:
        datos = json.loads(descifrar(texto, ttl=VIGENCIA))
    except (DatoIlegible, ValueError, AttributeError) as error:
        raise ConfirmacionInvalida from error
    esperado = (PROPOSITO, str(requerir_colegio_actual().pk), str(request.user.pk))
    if (datos.get("proposito"), datos.get("colegio"), datos.get("usuario")) != esperado:
        raise ConfirmacionInvalida
    if len(datos.get("filas", [])) > MAX_FILAS:
        raise ConfirmacionInvalida
    return datos


def aplicar(request, texto):
    datos = _leer_token(request, texto)
    filas = _limitar(_planear([Fila(**f) for f in datos["filas"]]))  # se revalida: la base pudo cambiar
    creados, actualizados = [], []
    for fila in filas:
        try:
            with transaction.atomic():
                if fila.accion == CREAR:
                    estudiante = Estudiante(
                        nombres=fila.nombres,
                        apellidos=fila.apellidos,
                        curso=fila.curso,
                        rut=fila.rut,
                        correo=fila.correo,
                    )
                    estudiante.save()
                    creados.append(str(estudiante.pk))
                elif fila.accion == ACTUALIZAR:
                    estudiante = Estudiante.objects.select_for_update().get(pk=fila.estudiante)
                    for campo in ("nombres", "apellidos", "curso", "rut"):
                        setattr(estudiante, campo, getattr(fila, campo))
                    estudiante.correo = fila.correo or estudiante.correo
                    estudiante.activo = True
                    estudiante.save()
                    actualizados.append(str(estudiante.pk))
        except (
            IntegrityError,
            Estudiante.DoesNotExist,
        ):  # otra persona registró el RUT o lo borró entretanto
            fila.accion, fila.motivo = OMITIR, "Cambió mientras se revisaba."
    conteos = _conteos(filas)
    resumen = {
        "filas": len(filas) + datos["omitidas"],
        "creados": len(creados),
        "actualizados": len(actualizados),
        "sin_cambios": conteos[SIN_CAMBIOS],
        "omitidos": conteos[OMITIR] + datos["omitidas"],
    }
    # Conteos y UUID, nunca nombres ni RUT (plan §8, R7).
    registrar_evento(
        Evento.Accion.ESTUDIANTES_IMPORTADOS,
        request=request,
        detalle={**resumen, "creados_ids": creados, "actualizados_ids": actualizados},
    )
    return resumen


# --- Plantilla --------------------------------------------------------------------------------------------

INSTRUCCIONES = [
    "Cómo usar esta plantilla",
    "1. Escribe un estudiante por fila en la hoja «Estudiantes», desde la fila 2. "
    "No cambies los encabezados.",
    "2. Nombres, Apellidos y Curso son obligatorios. Curso, por ejemplo: 5°B o II Medio A.",
    "3. RUT (opcional) con guion y dígito verificador: 12.345.678-5 o 12345678-5. "
    "Con RUT, si el estudiante ya existe se actualizan sus datos en vez de duplicarlo.",
    "4. Correo institucional (opcional). "
    "Si la celda queda vacía no se borra el correo que ya esté registrado.",
    "5. Sube el archivo en Estudiantes → Cargar desde Excel. Antes de guardar verás qué pasará "
    "con cada fila; las filas con errores se omiten y el resto se carga igual.",
    f"Máximo {MAX_FILAS:,} filas y 2 MB. Solo archivos .xlsx (Libro de Excel).".replace(",", "."),
    "El archivo no se guarda en el servidor: se lee y se descarta.",
]


def plantilla():
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Estudiantes"
    hoja.append(ENCABEZADOS_PLANTILLA)
    for celda, ancho in zip(hoja[1], (24, 28, 12, 16, 32), strict=True):
        celda.font = Font(bold=True)
        hoja.column_dimensions[celda.column_letter].width = ancho
    hoja.freeze_panes = "A2"
    ayuda = libro.create_sheet("Instrucciones")
    for linea in INSTRUCCIONES:
        ayuda.append([linea])
    ayuda["A1"].font = Font(bold=True)
    ayuda.column_dimensions["A"].width = 120
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()
