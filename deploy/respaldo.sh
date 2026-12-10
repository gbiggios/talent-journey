#!/usr/bin/env bash
# Respaldo diario cifrado (plan §7; spec 010, R6). Lo corre talent-respaldo.timer como root.
#
# pg_dump corre como superusuario de PostgreSQL (por socket local): el rol de la app no puede, porque RLS
# forzado le oculta las filas sin colegio activo. El volcado se cifra con la llave PÚBLICA antes de escribirse;
# la privada no está en el servidor.
set -euo pipefail

LOCAL=/var/backups/talent
COPIA=/mnt/respaldos           # otro disco del Proxmox (punto de montaje del contenedor)
DIAS=30
archivo="talent-$(date +%Y%m%d-%H%M).dump.age"

runuser -u postgres -- pg_dump --format=custom talent | age -R /etc/talent/respaldo.pub -o "$LOCAL/$archivo"
chmod 600 "$LOCAL/$archivo"
if mountpoint -q "$COPIA"; then
  cp "$LOCAL/$archivo" "$COPIA/$archivo"
else
  echo "AVISO: $COPIA no está montado: el respaldo quedó solo en el contenedor." >&2
fi
find "$LOCAL" "$COPIA" -maxdepth 1 -name 'talent-*.dump.age' -mtime +"$DIAS" -delete 2>/dev/null || true
echo "Respaldo $archivo ($(du -h "$LOCAL/$archivo" | cut -f1))."
