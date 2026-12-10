"""Lectura segura de planillas `.xlsx` subidas (plan §6; spec 007, research R4).

El archivo es una entrada no confiable: antes de dárselo a openpyxl se revisa que sea un ZIP de Excel, sin
macros y sin una descompresión desproporcionada. Se leen valores calculados, nunca fórmulas.
"""

import io
import zipfile

from openpyxl import load_workbook

MAX_DESCOMPRIMIDO = 30 * 1024 * 1024
MAX_FILAS = 2000
MAX_COLUMNAS = 20


class PlanillaInvalida(Exception):
    pass


def _revisar_zip(contenido):
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as archivo:
            entradas = archivo.infolist()
    except zipfile.BadZipFile as error:
        raise PlanillaInvalida("El archivo no es un Excel válido (.xlsx).") from error
    nombres = {e.filename for e in entradas}
    if "xl/workbook.xml" not in nombres:
        raise PlanillaInvalida("El archivo no es un Excel válido (.xlsx).")
    if any(n.lower().endswith("vbaproject.bin") for n in nombres):
        raise PlanillaInvalida(
            "El archivo tiene macros: guárdalo como «Libro de Excel (.xlsx)» y vuelve a subirlo."
        )
    if sum(e.file_size for e in entradas) > MAX_DESCOMPRIMIDO:
        raise PlanillaInvalida("El contenido del archivo es demasiado grande.")


def _texto(valor):
    if valor is None:
        return ""
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return " ".join(str(valor).split())


def leer_filas(contenido):
    """Encabezados y filas de la primera hoja: `(encabezados, [(número de fila, [textos])])`.

    La primera fila con algún dato es el encabezado; las filas vacías se saltan.
    """
    _revisar_zip(contenido)
    try:
        libro = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
    except Exception as error:  # openpyxl lanza tipos variados ante archivos dañados
        raise PlanillaInvalida("El archivo no es un Excel válido (.xlsx).") from error
    try:
        hoja = libro.worksheets[0]
        encabezados, filas = None, []
        for numero, fila in enumerate(hoja.iter_rows(max_col=MAX_COLUMNAS, values_only=True), start=1):
            textos = [_texto(v) for v in fila]
            if not any(textos):
                continue
            if encabezados is None:
                encabezados = textos
                continue
            filas.append((numero, textos))
            if len(filas) > MAX_FILAS:
                raise PlanillaInvalida(
                    f"El archivo tiene más de {MAX_FILAS:,} filas de datos.".replace(",", ".")
                )
    except PlanillaInvalida:
        raise
    except Exception as error:
        raise PlanillaInvalida("El archivo no es un Excel válido (.xlsx).") from error
    finally:
        libro.close()
    if encabezados is None:
        raise PlanillaInvalida("El archivo está vacío.")
    return encabezados, filas
