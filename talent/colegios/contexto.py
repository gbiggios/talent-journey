"""Colegio activo de la operación en curso (plan de seguridad §4, capas 1 y 2).

El middleware lo fija al inicio de cada petición a partir de la membresía validada del usuario y lo limpia al
terminar. Fuera de una petición (comandos, pruebas) se usa `en_colegio()`.

Capa 2 (spec 010, R5): el colegio activo también se fija en la conexión (`app.colegio_id`) y PostgreSQL aplica
políticas de fila (RLS) con ese valor; sin colegio fijado, la base no entrega filas de datos de colegio. Los
pocos módulos de plataforma que deben ver entre colegios usan `plataforma()` de forma explícita y acotada.
"""

from contextlib import contextmanager
from contextvars import ContextVar

from django.db import connection

_colegio_actual = ContextVar("colegio_actual", default=None)
_modo_plataforma = ContextVar("modo_plataforma", default=False)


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


def _en_bd(nombre, valor):
    """Fija una variable de la sesión de PostgreSQL que leen las políticas de RLS.

    Si la transacción ya falló, no se puede (ni hace falta): al revertirse, PostgreSQL devuelve la variable al
    valor que tenía al comenzar la transacción.
    """
    if connection.in_atomic_block and connection.needs_rollback:
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config(%s, %s, false)", [nombre, valor])


def _sincronizar_colegio():
    colegio = _colegio_actual.get()
    _en_bd("app.colegio_id", str(colegio.pk) if colegio is not None else "")


def fijar_colegio(colegio):
    token = _colegio_actual.set(colegio)
    _sincronizar_colegio()
    return token


def restablecer_colegio(token):
    _colegio_actual.reset(token)
    _sincronizar_colegio()


@contextmanager
def en_colegio(colegio):
    token = fijar_colegio(colegio)
    try:
        yield colegio
    finally:
        restablecer_colegio(token)


@contextmanager
def plataforma():
    """Permite a la base ver entre colegios (solo módulos de plataforma; lo vigila test_aislamiento)."""
    token = _modo_plataforma.set(True)
    _en_bd("app.plataforma", "on")
    try:
        yield
    finally:
        _modo_plataforma.reset(token)
        _en_bd("app.plataforma", "on" if _modo_plataforma.get() else "")
