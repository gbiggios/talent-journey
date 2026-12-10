#!/usr/bin/env bash
# Despliega (o actualiza) la app en el contenedor del piloto (spec 010). Como root, después de aprovisionar.sh.
#
#   bash desplegar.sh [rama]
set -euo pipefail

RAMA="${1:-v2-django}"
REPO="https://github.com/gbiggios/talent-journey.git"
APP=/opt/talent/app
COMO_TALENT=(runuser -u talent -- env PATH=/usr/local/bin:/usr/bin:/bin HOME=/opt/talent UV_CACHE_DIR=/opt/talent/.cache/uv UV_PYTHON_INSTALL_DIR=/opt/talent/.python)

echo "== Código ($RAMA)"
if [ ! -d "$APP/.git" ]; then
  "${COMO_TALENT[@]}" git clone --quiet --branch "$RAMA" "$REPO" "$APP"
else
  "${COMO_TALENT[@]}" git -C "$APP" fetch --quiet origin "$RAMA"
  "${COMO_TALENT[@]}" git -C "$APP" reset --quiet --hard "origin/$RAMA"
fi
echo "Versión: $("${COMO_TALENT[@]}" git -C "$APP" log --oneline -1)"

echo "== Dependencias exactas (uv.lock, sin las de desarrollo)"
(cd "$APP" && "${COMO_TALENT[@]}" /usr/local/bin/uv sync --quiet --frozen --no-dev --managed-python)

echo "== Migraciones, estáticos y revisión de producción"
manage() { (cd "$APP" && "${COMO_TALENT[@]}" bash -c "set -a; . /etc/talent/talent.env; set +a; .venv/bin/python manage.py $*"); }
manage migrate --noinput
manage collectstatic --noinput --verbosity 0
# nginx (www-data) solo puede atravesar /opt/talent y leer los estáticos; los secretos están en /etc/talent.
chmod o+x /opt/talent "$APP"
chmod -R o+rX "$APP/staticfiles"
manage check --deploy --fail-level WARNING

echo "== Servicios"
install -m 644 "$APP"/deploy/systemd/*.service "$APP"/deploy/systemd/*.timer /etc/systemd/system/
sed "s/__ROUTER_TAILSCALE__/$(cat /etc/talent/router-tailscale)/g" "$APP/deploy/nginx/talent.conf" \
  > /etc/nginx/sites-available/talent
install -m 644 "$APP/deploy/nginx/talent_proxy.conf" /etc/nginx/talent_proxy.conf
ln -sf /etc/nginx/sites-available/talent /etc/nginx/sites-enabled/talent
rm -f /etc/nginx/sites-enabled/default
nginx -t -q
systemctl daemon-reload
systemctl enable --now mailpit talent-web >/dev/null
systemctl restart talent-web
systemctl enable --now talent-respaldo.timer talent-retencion.timer talent-vigilar.timer talent-sesiones.timer >/dev/null
systemctl reload nginx
echo "Desplegado."
