"""Row Level Security en las tablas de datos de colegio (spec 010, R5; plan §4, capa 2).

FORCE hace que la política se aplique también al dueño de las tablas (el rol de la app). Un superusuario de
PostgreSQL se la salta siempre: la app nunca se conecta como superusuario. Una tabla nueva de colegio debe sumarse
aquí o en una migración posterior (lo exige tests/test_rls.py).
"""

from django.db import migrations

TABLAS = [
    "catalogos_anioescolar",
    "catalogos_bloquehorario",
    "catalogos_estudiante",
    "catalogos_inscripcion",
    "catalogos_sala",
    "catalogos_taller",
    "clases_asistencia",
    "clases_bitacora",
    "clases_clase",
    "clases_periodosinclases",
    "clases_planificacion",
    "colegios_invitacion",
]
CONDICION = (
    "current_setting('app.plataforma', true) = 'on' "
    "OR colegio_id::text = current_setting('app.colegio_id', true)"
)


def _activar(tabla):
    return (
        f"ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY; "
        f"ALTER TABLE {tabla} FORCE ROW LEVEL SECURITY; "
        f"CREATE POLICY aislamiento_colegio ON {tabla} USING ({CONDICION}) WITH CHECK ({CONDICION});"
    )


def _desactivar(tabla):
    return (
        f"DROP POLICY IF EXISTS aislamiento_colegio ON {tabla}; "
        f"ALTER TABLE {tabla} NO FORCE ROW LEVEL SECURITY; "
        f"ALTER TABLE {tabla} DISABLE ROW LEVEL SECURITY;"
    )


class Migration(migrations.Migration):
    dependencies = [
        ("catalogos", "0004_estudiante_anonimizado_en_estudiante_bloqueado_and_more"),
        ("clases", "0002_bitacora_planificacion"),
        ("colegios", "0005_colegio_contrato_aceptado_en_and_more"),
    ]

    operations = [migrations.RunSQL(_activar(t), _desactivar(t)) for t in TABLAS]
