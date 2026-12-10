#!/usr/bin/env bash
# Conteo de filas de cada tabla del piloto, para comparar con una restauración (spec 010, R6). Como root.
set -euo pipefail
runuser -u postgres -- psql -d talent -At <<'SQL'
SELECT format('SELECT %L || '' '' || count(*) FROM %I;', tablename, tablename)
FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename
\gexec
SQL
