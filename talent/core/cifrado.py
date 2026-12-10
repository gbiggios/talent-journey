"""Cifrado de campos (plan de seguridad §7, research R3 de la spec 002).

MultiFernet (AES-128-CBC + HMAC-SHA256). Las llaves viven fuera de la base de datos (`CIFRADO_LLAVES`): la
primera cifra y todas descifran, así se puede rotar agregando una llave nueva adelante sin perder datos.
"""

from functools import cache

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import models


class DatoIlegible(Exception):
    """El dato cifrado no se puede descifrar con ninguna de las llaves configuradas."""


@cache
def _fernet(llaves):
    try:
        return MultiFernet([Fernet(llave.encode()) for llave in llaves])
    except (ValueError, TypeError) as error:
        raise ImproperlyConfigured("CIFRADO_LLAVES contiene una llave inválida.") from error


def _motor():
    return _fernet(tuple(settings.CIFRADO_LLAVES))


def cifrar(texto):
    return _motor().encrypt(texto.encode()).decode()


def descifrar(token, ttl=None):
    """`ttl` en segundos: un token más antiguo se trata como ilegible."""
    try:
        return _motor().decrypt(token.encode(), ttl=ttl).decode()
    except InvalidToken as error:
        raise DatoIlegible("No se pudo descifrar el dato con las llaves configuradas.") from error


def nueva_llave():
    return Fernet.generate_key().decode()


class CampoCifrado(models.TextField):
    """Texto que se guarda cifrado y se lee en claro.

    No permite búsquedas por valor: para eso se usa un índice ciego (HMAC).
    """

    def from_db_value(self, value, expression, connection):
        return None if value is None else descifrar(value)

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        return None if value is None else cifrar(value)
