"""US2 · Aislamiento también en la base de datos: Row Level Security (spec 010, FR-004)."""

import pytest
from django.apps import apps
from django.db import DatabaseError, connection, transaction

from talent.colegios.contexto import en_colegio, plataforma
from talent.colegios.models import ColegioModel

from .fabricas import crear_estudiante


def _contar(tabla="catalogos_estudiante"):
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT count(*) FROM {tabla}")  # noqa: S608  (nombre fijo de la prueba)
        return cursor.fetchone()[0]


@pytest.mark.django_db
def test_la_app_no_se_conecta_como_superusuario():
    """Un superusuario o un rol con BYPASSRLS se salta las políticas: la app nunca debe usarlos (R5)."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        assert cursor.fetchone() == (False, False)


@pytest.mark.django_db
def test_toda_tabla_de_colegio_tiene_rls_forzado():
    tablas = sorted(m._meta.db_table for m in apps.get_models() if issubclass(m, ColegioModel))
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT c.relname FROM pg_class c JOIN pg_policies p ON p.tablename = c.relname "
            "WHERE c.relrowsecurity AND c.relforcerowsecurity AND p.policyname = 'aislamiento_colegio'"
        )
        protegidas = {fila[0] for fila in cursor.fetchall()}
    assert [t for t in tablas if t not in protegidas] == []


def test_una_consulta_cruda_solo_ve_su_colegio(colegio_a, colegio_b):
    crear_estudiante(colegio_a)
    crear_estudiante(colegio_a)
    crear_estudiante(colegio_b)
    assert _contar() == 0  # sin colegio activo, nada
    with en_colegio(colegio_a):
        assert _contar() == 2
    with en_colegio(colegio_b):
        assert _contar() == 1
    with plataforma():
        assert _contar() == 3
    assert _contar() == 0  # el modo plataforma no queda pegado en la conexión


def test_no_se_escribe_en_otro_colegio(colegio_a, colegio_b):
    estudiante = crear_estudiante(colegio_a)
    with en_colegio(colegio_a):
        with pytest.raises(DatabaseError, match="row-level security"), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE catalogos_estudiante SET colegio_id = %s WHERE id = %s",
                    [colegio_b.pk, estudiante.pk],
                )
        with pytest.raises(DatabaseError, match="row-level security"), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO catalogos_sala (id, colegio_id, nombre, nombre_normalizado, activa, creado, "
                    "modificado) VALUES (gen_random_uuid(), %s, 'Robada', 'robada', true, now(), now())",
                    [colegio_b.pk],
                )
    with en_colegio(colegio_b):
        with connection.cursor() as cursor:
            cursor.execute("UPDATE catalogos_estudiante SET curso = 'X' WHERE id = %s", [estudiante.pk])
            assert cursor.rowcount == 0  # desde B, la fila de A no existe


def test_el_contexto_anidado_se_restablece(colegio_a, colegio_b):
    crear_estudiante(colegio_a)
    with en_colegio(colegio_b):
        with en_colegio(colegio_a):
            assert _contar() == 1
        assert _contar() == 0
