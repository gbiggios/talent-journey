# Research: Despliegue del piloto (ensayo)

## R1. Dónde y cómo corre

- **Decision:** un contenedor LXC nuevo (CT 117 `talent-piloto`, Debian 12) en el Proxmox del mini PC, con:
  - nginx (TLS, cabeceras, límite de tasa, estáticos);
  - gunicorn en `127.0.0.1:8001`, como usuario `talent` sin privilegios;
  - PostgreSQL 17 escuchando solo en `localhost`;
  - Mailpit como SMTP local del ensayo;
  - temporizadores systemd.

  La base de desarrollo (CT 116) sigue separada.
- **Rationale:** un piloto pequeño no justifica separar app y base; dejar la base sin red cumple "nunca expuesta"
  (plan §7).

## R2. Solo por Tailscale

- **Decision:** el router de Tailscale (CT 111) ya publica la red local en la tailnet y hace SNAT, así que todo el
  tráfico de la tailnet llega desde `10.51.79.139`. nginx acepta solo esa IP (`allow`/`deny`) y nftables lo repite en
  el contenedor.
- **Rationale:** dos capas, sin instalar Tailscale dentro del contenedor (requeriría autenticarlo).
- **Limitación:** la auditoría y el bloqueo por intentos ven la IP del router, no la del equipo. En un piloto
  real el proxy recibe la IP pública de cada cliente.

## R3. TLS sin dominio público

- **Decision:** una autoridad certificadora propia del ensayo (`openssl`), con el certificado del piloto para su IP
  y su nombre. El `ca.crt` se entrega a los clientes de prueba (curl, Playwright, ZAP); la llave de la CA queda
  fuera del contenedor.
- **Rationale:** HTTPS real y verificable sin dominio. En un piloto real: Let's Encrypt.

## R4. IP real detrás del proxy

- **Decision:** `IPRealMiddleware` (primero en la cadena) reemplaza `REMOTE_ADDR` por `X-Real-IP` solo si la
  conexión viene de un proxy listado en `PROXIES_CONFIABLES` (`127.0.0.1` en el piloto). django-axes lee solo
  `REMOTE_ADDR` (`AXES_IPWARE_META_PRECEDENCE_ORDER`). nginx reescribe `X-Real-IP` y `X-Forwarded-For`.
- **Rationale:** sin esto, todo se vería como `127.0.0.1` (bloqueo por intentos compartido) o, peor, un cliente
  podría elegir su IP con una cabecera.

## R5. Row Level Security

- **Decision:** una migración habilita y **fuerza** RLS en todas las tablas de `ColegioModel` con la política:
  - una fila se ve o escribe si `colegio_id::text = current_setting('app.colegio_id', true)`;
  - o si `current_setting('app.plataforma', true) = 'on'`.

  `fijar_colegio`/`restablecer_colegio` hacen `set_config('app.colegio_id', …)` en la conexión; el modo plataforma
  es un administrador de contexto `plataforma()` usado solo donde ya se permitía `sin_aislamiento`:
  - el aviso de acceso entre colegios;
  - la invitación;
  - los conteos del panel de plataforma.

  Una prueba exige RLS forzado en toda tabla de colegio.
- **Rationale:** si la app olvida filtrar, la base igual no entrega filas ajenas; sin colegio fijado, no entrega
  nada (falla cerrado, igual que `ColegioManager`).
- **Detalles:**
  - el superusuario de Postgres se salta RLS: el piloto y la base de desarrollo usan un rol sin superusuario;
  - en CI el contenedor de Postgres crea un rol sin superusuario para las pruebas;
  - las pruebas de RLS cambian a un rol limitado si la conexión es de superusuario.

## R6. Respaldos

- **Decision:** `respaldo.sh` (temporizador 02:30):
  - `pg_dump -Fc` cifrado con `age` a una llave pública;
  - el archivo en `/var/backups/talent` y una copia en un punto de montaje del disco `hdd500` del Proxmox;
  - borra los de más de 30 días.

  La llave privada vive fuera del servidor (PC del operador). La prueba de restauración descifra con esa llave
  (por stdin, sin escribirla en el servidor) y restaura en una base de prueba del CT 116, comparando conteos.
- **Rationale:** plan §7. Otro disco del mismo equipo no es "fuera del sitio": en un piloto real, un
  almacenamiento externo cifrado.

## R7. Vigilancia

- **Decision:** comando `vigilar --minutos 60` (temporizador horario) que revisa la auditoría y envía un correo a
  `ADMINS` si encuentra:
  - ≥ 10 logins fallidos por IP;
  - cuentas bloqueadas;
  - ≥ 5 exportes por persona, o un exporte completo;
  - ≥ 10 accesos entre colegios por persona;
  - soporte, eliminación de colegios o rotación de llaves.

  Los errores 500 van por el `AdminEmailHandler` de Django. Las alertas también quedan en el journal.
- **Rationale:** plan §8; GlitchTip/Sentry es demasiado para un ensayo y queda como paso del piloto real.

## R8. Secretos y llaves

- **Decision:** `/etc/talent/talent.env` (root:talent, 640) generado en el contenedor al aprovisionar. Una copia de
  `CIFRADO_LLAVES`, `INDICE_CIEGO_LLAVE` y la llave privada de respaldos queda en el PC del operador
  (`build/piloto/`, fuera de git) para trasladarla a un gestor de contraseñas.

## R9. Verificación

- **Decision:**
  - ZAP 2.x del PC en modo rápido (spider + escaneo activo) contra el piloto, con informe en `build/piloto/`;
  - simulacro de fuerza bruta con un guion, seguido de la detección (`vigilar`) y la contención (desactivar la
    cuenta y cerrar sesiones), documentado en `memoria/simulacros/`.
