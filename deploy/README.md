# Despliegue del piloto (spec 010)

Cómo se levantó el **ensayo** del piloto en un contenedor LXC del mini PC (Proxmox), accesible solo por Tailscale.
Todo lo que cambia en un piloto real está en la última sección.

```text
Equipo en la tailnet ──Tailscale──▶ router (CT 111, 10.51.79.139) ──LAN──▶ CT 117 talent-piloto
                                                                           ├─ nftables: 80/443 solo desde el router
                                                                           ├─ nginx: TLS, cabeceras, límite de tasa
                                                                           ├─ gunicorn (127.0.0.1:8001, usuario talent)
                                                                           ├─ PostgreSQL 17 (solo localhost, RLS)
                                                                           ├─ Mailpit (SMTP local del ensayo)
                                                                           └─ temporizadores: respaldo, retención,
                                                                              vigilancia, sesiones
```

## 1. Contenedor

En el host Proxmox:

```bash
mkdir -p /mnt/hdd500/respaldos-talent && chown 100000:100000 /mnt/hdd500/respaldos-talent
pct create 117 local:vztmpl/debian-12-standard_12.12-1_amd64.tar.zst --hostname talent-piloto \
  --memory 1024 --swap 512 --cores 2 --rootfs local-lvm:8 \
  --net0 name=eth0,bridge=vmbr0,ip=dhcp,type=veth --unprivileged 1 --features nesting=1 --onboot 1 \
  --mp0 /mnt/hdd500/respaldos-talent,mp=/mnt/respaldos
pct start 117 && pct exec 117 -- hostname -I
```

`/mnt/respaldos` es otro disco físico: ahí va la copia de cada respaldo.

## 2. Aprovisionar (una vez)

```bash
pct push 117 deploy/aprovisionar.sh /root/aprovisionar.sh
pct exec 117 -- bash /root/aprovisionar.sh <IP-del-contenedor> [IP-del-router-de-Tailscale]
```

Instala nginx, PostgreSQL 17 (UTF-8, solo `localhost`), uv, age, Mailpit y nftables. Además:
- crea el usuario `talent` y el rol de base de datos `talent`, **sin superusuario** (para que RLS aplique);
- genera `/etc/talent/talent.env` (640, root:talent) con secretos aleatorios;
- genera la CA del ensayo y el certificado del piloto;
- genera la llave de los respaldos y deja solo la pública.

**Llaves fuera del servidor.** El script deja en `/root/entregar/`:
- `ca.key` y `ca.crt`;
- `respaldo.key` (llave privada de los respaldos);
- `llaves-app.env` (copia de `CIFRADO_LLAVES`, `INDICE_CIEGO_LLAVE` y demás).

Cópialas al equipo del operador (y una segunda copia en otro medio que no sea el servidor) y bórralas de él:

```bash
for f in ca.key ca.crt respaldo.key llaves-app.env; do pct pull 117 /root/entregar/$f ./$f; done
pct exec 117 -- bash -c 'shred -u /root/entregar/* && rmdir /root/entregar'
```

Sin `CIFRADO_LLAVES` los datos cifrados (RUT, correos, notas, bitácoras) **no se recuperan**; sin `respaldo.key`,
los respaldos tampoco.

## 3. Desplegar (cada versión)

```bash
pct exec 117 -- bash -c 'cd /opt/talent/app 2>/dev/null && runuser -u talent -- git pull -q; true'
pct exec 117 -- bash -c 'cp /opt/talent/app/deploy/desplegar.sh /root/ 2>/dev/null; bash /root/desplegar.sh'
```

(La primera vez, `pct push` de `deploy/desplegar.sh`.)

`desplegar.sh`:
- trae la rama `v2-django` desde GitHub;
- instala las dependencias exactas de `uv.lock` (sin las de desarrollo);
- corre `migrate`, `collectstatic` y `check --deploy`;
- instala nginx y las unidades systemd, y reinicia.

Datos de demostración (sintéticos) y operador:

```bash
pct exec 117 -- bash -c 'cd /opt/talent/app && runuser -u talent -- bash -c "set -a; . /etc/talent/talent.env; set +a; \
  .venv/bin/python manage.py datos_demo && .venv/bin/python manage.py createsuperuser"'
```

## 4. Operación

| Qué | Cómo |
|---|---|
| Estado | `systemctl status talent-web nginx postgresql mailpit` · `systemctl list-timers 'talent-*'` |
| Registros | `journalctl -u talent-web -f` · `/var/log/nginx/` |
| Correos del ensayo | `curl -s http://127.0.0.1:8025/api/v1/messages` (dentro del contenedor) |
| Respaldo a mano | `systemctl start talent-respaldo` → `/var/backups/talent/` y `/mnt/respaldos/` |
| Prueba de restauración | En un servidor de pruebas con PostgreSQL 17 y age: `bash restaurar_prueba.sh respaldo.dump.age < respaldo.key`, y comparar con `bash contar_tablas.sh` en el piloto |
| Vigilancia a mano | `manage.py vigilar --minutos 60` (lo corre `talent-vigilar.timer` cada hora) |
| Rotar llaves | Llave nueva primera en `CIFRADO_LLAVES` → `manage.py rotar_llaves --aplicar` → retirar la antigua |
| Si cambia la IP | Actualizar `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` en `talent.env` y regenerar el certificado (borrar `/etc/nginx/tls/talent.crt` y volver a correr `aprovisionar.sh`) |

Temporizadores (hora de Chile):
- respaldo a las 02:30;
- retención a las 03:15;
- sesiones a las 04:00;
- vigilancia cada hora.

## 5. Lo que cambia en un piloto real

- **Dominio y Let's Encrypt** en vez de la CA del ensayo; quitar el filtro de IP del router y exponer solo 443.
- **IP real de cada cliente:** en el ensayo todo llega con la IP del router de Tailscale (por su SNAT), así que la
  auditoría y el bloqueo por intentos la comparten. En un piloto real nginx recibe la IP pública.
- **Correo real** (SMTP con TLS) en vez de Mailpit.
- **Copia de respaldos fuera del sitio** (almacenamiento externo cifrado), no solo otro disco del mismo equipo.
- **Monitoreo de errores** autoalojado (GlitchTip) además del correo al operador.
- **Django 6.2 LTS** cuando salga (abril de 2027).
- **Documentos legales** revisados por un abogado (`docs/legal/` son borradores).

## 6. Escaneo OWASP ZAP (2026-12-09)

ZAP 2.17 en modo rápido (araña + escaneo activo, sin autenticar) contra `https://10.51.79.16/`: **0 alertas altas, 0
medias, 0 bajas** y 6 informativas, todas esperables:

| Informativa | Por qué no requiere cambios |
|---|---|
| Authentication Request Identified | Detectó el formulario de `/entrar/` |
| Session Management Response Identified | Detectó las cookies de sesión (`__Host-`, `Secure`, `HttpOnly`) |
| Information Disclosure - Suspicious Comments | Comentarios dentro de htmx y Bootstrap minificados |
| Re-examine Cache-control Directives | Recordatorio general; las descargas con datos ya van con `no-store` (spec 006) |
| User Agent Fuzzer | Prueba de respuestas por agente de usuario, sin diferencias explotables |
| User Controllable HTML Element Attribute | El parámetro `next` del login se refleja en un campo oculto, escapado por Django |
