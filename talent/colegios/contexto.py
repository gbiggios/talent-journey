"""Colegio activo de la operación en curso (plan de seguridad §4, capa 1).

El middleware lo fija al inicio de cada petición a partir de la membresía validada del usuario y lo limpia al
terminar. Fuera de una petición (comandos, pruebas) se usa `en_colegio()`.
"""

from contextlib import contextmanager
from contextvars import ContextVar

_colegio_actual = ContextVar("colegio_actual", default=None)


class ColegioNoDefinido(RuntimeError):
    """Se intentó leer o escribir datos de un colegio sin saber de qué colegio."""


class AccesoEntreColegios(RuntimeError):
    """Se intentó escribir un objeto de un colegio distinto al colegio activo."""


def colegio_actual():
    return _colegio_actual.get()


def requerir_colegio_actual():
    colegio = _colegio_actual.get()
    if colegio is None:
        raise ColegioNoDefinido("No hay colegio activo: la consulta se rechaza para no mezclar colegios.")
    return colegio


def fijar_colegio(colegio):
    return _colegio_actual.set(colegio)


def restablecer_colegio(token):
    _colegio_actual.reset(token)


@contextmanager
def en_colegio(colegio):
    token = fijar_colegio(colegio)
    try:
        yield colegio
    finally:
        restablecer_colegio(token)
