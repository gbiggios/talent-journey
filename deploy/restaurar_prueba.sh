#!/usr/bin/env bash
# Prueba de restauración (plan §7; spec 010, R6). Corre como root en un servidor de PRUEBAS con PostgreSQL 17,
# nunca en el piloto. La llave privada llega por la entrada estándar y no se escribe en disco:
#
#   bash restaurar_prueba.sh /tmp/talent-AAAAMMDD-HHMM.dump.age < respaldo.key
#
# Restaura en la base "talent_restaurada" (la recrea) e imprime el conteo de filas de cada tabla, para
# compararlo con el piloto.
set -euo pipefail

RESPALDO="${1:?Falta el archivo .dump.age}"
BASE=talent_restaurada

runuser -u postgres -- dropdb --if-exists "$BASE"
runuser -u postgres -- createdb "$BASE"
LLAVE="$(cat)"  # la llave privada llega por stdin y solo vive en memoria
age -d -i <(printf '%s\n' "$LLAVE") "$RESPALDO" | runuser -u postgres -- pg_restore --no-owner --no-privileges -d "$BASE"
unset LLAVE
# Conteo real de cada tabla (mismo formato que contar_tablas.sh en el piloto).
runuser -u postgres -- psql -d "$BASE" -At <<'SQL'
SELECT format('SELECT %L || '' '' || count(*) FROM %I;', tablename, tablename)
FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename
\gexec
SQL
