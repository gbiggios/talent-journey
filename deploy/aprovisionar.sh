#!/usr/bin/env bash
# Aprovisiona un contenedor Debian 12 para el piloto (spec 010). Se corre UNA vez, como root, dentro del
# contenedor. Es idempotente: no pisa secretos ni llaves que ya existan.
#
#   bash aprovisionar.sh <ip-del-piloto> [ip-del-router-de-tailscale]
#
# Deja en /root/entregar/ la llave de la CA y la llave privada de los respaldos: el operador las copia FUERA
# del servidor y las borra de aquí (ver deploy/README.md).
set -euo pipefail

IP="${1:?Falta la IP del piloto}"
ROUTER_TAILSCALE="${2:-10.51.79.139}"
NOMBRE="talent-piloto"
MAILPIT_VERSION="v1.21.8"
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8

echo "== Paquetes"
apt-get update -qq
apt-get install -y -qq curl ca-certificates gnupg git nginx age nftables openssl >/dev/null
if [ ! -f /etc/apt/sources.list.d/pgdg.list ]; then
  install -d /usr/share/postgresql-common/pgdg
  curl -fsSL -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc https://www.postgresql.org/media/keys/ACCC4CF8.asc
  echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt bookworm-pgdg main" \
    > /etc/apt/sources.list.d/pgdg.list
  apt-get update -qq
fi
apt-get install -y -qq postgresql-17 >/dev/null
if ! pg_lsclusters | grep -q "17 *main.*UTF"; then
  # El cluster por defecto queda en SQL_ASCII con el locale C del contenedor: se recrea en UTF-8.
  if ! su postgres -c "psql -Atc 'SHOW server_encoding'" | grep -q UTF8; then
    pg_dropcluster 17 main --stop
    pg_createcluster 17 main --encoding UTF8 --locale C.UTF-8 --start >/dev/null
  fi
fi
# listen_addresses queda en 'localhost' (valor por defecto): la base no escucha en la red.

if ! command -v uv >/dev/null; then
  curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh >/dev/null
fi
if [ ! -x /usr/local/bin/mailpit ]; then
  curl -fsSL "https://github.com/axllent/mailpit/releases/download/${MAILPIT_VERSION}/mailpit-linux-amd64.tar.gz" \
    | tar -xz -C /usr/local/bin mailpit
fi

# Hora de Chile: los temporizadores y los nombres de los respaldos usan la hora local.
ln -sf /usr/share/zoneinfo/America/Santiago /etc/localtime && echo America/Santiago > /etc/timezone

echo "== Usuario y carpetas"
id talent >/dev/null 2>&1 || useradd --system --home /opt/talent --shell /usr/sbin/nologin talent
install -d -o talent -g talent -m 750 /opt/talent
install -d -o root -g talent -m 750 /etc/talent
install -d -o root -g root -m 700 /var/backups/talent /root/entregar
install -d -m 755 /etc/nginx/tls

echo "== Base de datos (rol sin superusuario: RLS aplica, spec 010 R5)"
if [ ! -f /etc/talent/talent.env ]; then
  CLAVE_BD="$(openssl rand -hex 24)"
  su postgres -c "psql -v ON_ERROR_STOP=1 -q" <<SQL
CREATE ROLE talent LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD '${CLAVE_BD}';
CREATE DATABASE talent OWNER talent;
SQL
  fernet="$(openssl rand -base64 32 | tr '+/' '-_')"
  umask 027
  cat > /etc/talent/talent.env <<ENV
DJANGO_SETTINGS_MODULE=config.settings.prod
DJANGO_SECRET_KEY=$(openssl rand -hex 32)
AUDITORIA_HMAC_KEY=$(openssl rand -hex 32)
INDICE_CIEGO_LLAVE=$(openssl rand -hex 32)
CIFRADO_LLAVES=${fernet}
ADMIN_URL=plataforma-$(openssl rand -hex 8)
ALLOWED_HOSTS=${IP},${NOMBRE}
CSRF_TRUSTED_ORIGINS=https://${IP},https://${NOMBRE}
PROXIES_CONFIABLES=127.0.0.1
POSTGRES_DB=talent
POSTGRES_USER=talent
POSTGRES_PASSWORD=${CLAVE_BD}
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
EMAIL_HOST=127.0.0.1
EMAIL_PORT=1025
EMAIL_USE_TLS=0
DEFAULT_FROM_EMAIL="Talent Journey <no-responder@talent-piloto.local>"
ADMINS=operador@ejemplo.cl
LOG_LEVEL=INFO
DEMO_PASSWORD=$(openssl rand -base64 18 | tr -d '/+=')
ENV
  chown root:talent /etc/talent/talent.env
  chmod 640 /etc/talent/talent.env
  # Copia de las llaves que no se pueden perder (sin ellas los datos cifrados no se recuperan, R8).
  grep -E '^(CIFRADO_LLAVES|INDICE_CIEGO_LLAVE|DJANGO_SECRET_KEY|AUDITORIA_HMAC_KEY|ADMIN_URL|DEMO_PASSWORD)=' \
    /etc/talent/talent.env > /root/entregar/llaves-app.env
fi

echo "== TLS con una CA propia del ensayo (R3)"
if [ ! -f /etc/nginx/tls/talent.crt ]; then
  cd /root/entregar
  # Extensiones completas: los clientes estrictos (Python 3.13, navegadores) exigen keyUsage en la CA y AKI/SKI.
  openssl req -x509 -newkey rsa:3072 -nodes -days 825 -keyout ca.key -out ca.crt \
    -subj "/CN=Talent Journey CA de ensayo" \
    -addext "basicConstraints=critical,CA:TRUE,pathlen:0" \
    -addext "keyUsage=critical,keyCertSign,cRLSign" \
    -addext "subjectKeyIdentifier=hash" >/dev/null 2>&1
  openssl req -newkey rsa:2048 -nodes -keyout /etc/nginx/tls/talent.key -out /tmp/talent.csr \
    -subj "/CN=${NOMBRE}" >/dev/null 2>&1
  printf "%s\n" "subjectAltName=IP:${IP},DNS:${NOMBRE}" "extendedKeyUsage=serverAuth" \
    "keyUsage=critical,digitalSignature,keyEncipherment" "basicConstraints=critical,CA:FALSE" \
    "subjectKeyIdentifier=hash" "authorityKeyIdentifier=keyid,issuer" > /tmp/san.ext
  openssl x509 -req -in /tmp/talent.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 397 \
    -extfile /tmp/san.ext -out /etc/nginx/tls/talent.crt >/dev/null 2>&1
  chmod 600 /etc/nginx/tls/talent.key
  rm -f /tmp/talent.csr /tmp/san.ext
  cd - >/dev/null
fi

echo "== Llave de los respaldos (R6): la pública queda, la privada sale del servidor"
if [ ! -f /etc/talent/respaldo.pub ]; then
  age-keygen -o /root/entregar/respaldo.key 2>/dev/null
  age-keygen -y /root/entregar/respaldo.key > /etc/talent/respaldo.pub
fi

echo "== Cortafuegos: HTTP(S) solo desde el router de Tailscale (R2)"
cat > /etc/nftables.conf <<NFT
#!/usr/sbin/nft -f
flush ruleset
table inet filtro {
  chain entrada {
    type filter hook input priority 0; policy drop;
    iif lo accept
    ct state established,related accept
    ip protocol icmp accept
    ip6 nexthdr icmpv6 accept
    udp sport 67 udp dport 68 accept
    ip saddr ${ROUTER_TAILSCALE} tcp dport { 80, 443 } accept
  }
}
NFT
systemctl enable --now nftables >/dev/null 2>&1 || echo "AVISO: nftables no se pudo activar en este contenedor; queda el filtro de nginx."
nft -f /etc/nftables.conf || echo "AVISO: no se cargaron las reglas de nftables; queda el filtro de nginx."
echo "${ROUTER_TAILSCALE}" > /etc/talent/router-tailscale

echo "Listo. Copia /root/entregar/ fuera del servidor y bórralo. Luego: bash desplegar.sh"
