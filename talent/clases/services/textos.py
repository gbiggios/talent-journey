"""Control de privacidad de los textos libres (spec 005, research R6; plan de seguridad §3).

Rechaza el nombre y primer apellido de un inscrito del taller, o un RUT. Es una ayuda, no una garantía:
no detecta apodos, iniciales ni nombres sueltos (un "Rosa" o "Luz" suelto no se rechaza, para evitar
falsos positivos).
"""

import re
import unicodedata

from talent.catalogos.models import Estudiante
from talent.catalogos.services.talleres import Rechazo

RUT = re.compile(r"(?<![\w.])\d{1,2}\.?\d{3}\.?\d{3}\s?-\s?[\dkK](?!\w)")


class TextoIdentifica(Rechazo):
    def __init__(self, campo, mensaje):
        super().__init__(mensaje)
        self.campo = campo


def normalizar(texto):
    """Sin tildes, en minúsculas y con un espacio entre palabras (y en los bordes, para comparar palabras)."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    return " " + " ".join(re.sub(r"[^\w]+", " ", sin_tildes.casefold()).split()) + " "


def _nombres_del_taller(taller):
    inscritos = Estudiante.objects.filter(
        inscripciones__taller=taller, inscripciones__activa=True
    ).values_list("nombres", "apellidos")
    for nombres, apellidos in inscritos:
        nombre, apellido = nombres.split()[0], apellidos.split()[0]
        yield normalizar(f"{nombre} {apellido}"), f"{nombre} {apellido}"


def revisar(taller, **textos):
    """`textos`: {campo: texto}. Lanza TextoIdentifica con el campo y la sugerencia."""
    nombres = list(_nombres_del_taller(taller))
    for campo, texto in textos.items():
        if not texto:
            continue
        if RUT.search(texto):
            raise TextoIdentifica(campo, "El texto incluye un RUT: quítalo, no hace falta para el registro.")
        comparable = normalizar(texto)
        for buscado, original in nombres:
            if buscado in comparable:
                iniciales = ". ".join(p[0].upper() for p in original.split()) + "."
                raise TextoIdentifica(
                    campo,
                    f"El texto nombra a {original}, inscrita/o en el taller. "
                    f"Usa sus iniciales ({iniciales}) o «un estudiante».",
                )
