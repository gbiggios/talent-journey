"""RUT chileno: normalización, dígito verificador y formato (spec 003, R2)."""

import re

_FORMA = re.compile(r"^(\d{1,8})-?([\dK])$")


class RutInvalido(ValueError):
    """El texto no es un RUT con dígito verificador válido."""


def _digito_verificador(cuerpo):
    suma, factor = 0, 2
    for digito in reversed(cuerpo):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - suma % 11
    return {11: "0", 10: "K"}.get(resto, str(resto))


def normalizar(texto):
    """'12.345.678-k ' → '12345678-K'. Lanza RutInvalido si el formato o el dígito verificador no calzan."""
    limpio = re.sub(r"[.\s]", "", texto or "").upper()
    coincidencia = _FORMA.match(limpio)
    if not coincidencia:
        raise RutInvalido("El RUT debe tener la forma 12345678-5.")
    cuerpo, dv = coincidencia.groups()
    cuerpo = cuerpo.lstrip("0") or "0"
    if _digito_verificador(cuerpo) != dv:
        raise RutInvalido("El dígito verificador del RUT no es correcto.")
    return f"{cuerpo}-{dv}"


def es_valido(texto):
    try:
        normalizar(texto)
    except RutInvalido:
        return False
    return True


def formatear(rut_normalizado):
    """'12345678-5' → '12.345.678-5' (para mostrar)."""
    cuerpo, dv = rut_normalizado.split("-")
    con_puntos = f"{int(cuerpo):,}".replace(",", ".")
    return f"{con_puntos}-{dv}"
