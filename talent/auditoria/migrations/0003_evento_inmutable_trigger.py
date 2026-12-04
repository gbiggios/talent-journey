"""Auditoría inmutable a nivel de base de datos (plan §8, research R8).

Aunque la aplicación ya rechaza modificar o borrar eventos, este trigger lo impide también para cualquier
sentencia SQL directa. Solo el dueño de la base podría quitarlo (y en producción la app no es dueña, spec 010).
"""

from django.db import migrations

CREAR = """
CREATE OR REPLACE FUNCTION auditoria_evento_inmutable() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'Los eventos de auditoría son inmutables (% bloqueado)', TG_OP;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER auditoria_evento_inmutable
BEFORE UPDATE OR DELETE ON auditoria_evento
FOR EACH ROW EXECUTE FUNCTION auditoria_evento_inmutable();

CREATE TRIGGER auditoria_evento_sin_truncate
BEFORE TRUNCATE ON auditoria_evento
FOR EACH STATEMENT EXECUTE FUNCTION auditoria_evento_inmutable();
"""

QUITAR = """
DROP TRIGGER IF EXISTS auditoria_evento_sin_truncate ON auditoria_evento;
DROP TRIGGER IF EXISTS auditoria_evento_inmutable ON auditoria_evento;
DROP FUNCTION IF EXISTS auditoria_evento_inmutable();
"""


class Migration(migrations.Migration):
    dependencies = [("auditoria", "0002_initial")]

    operations = [migrations.RunSQL(CREAR, QUITAR)]
