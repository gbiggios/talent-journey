# Quickstart / guion de verificación: spec 010

1. **Automático:** `uv run pytest` y el resto del bloque de CI (con RLS activo).
2. **Piloto:** desde el PC con Tailscale, `curl --cacert build/piloto/ca.crt -I https://<ip>/entrar/` → 200 con
   HSTS; `http://` → 301; desde una IP que no es el router de Tailscale → rechazo.
3. **Navegador:** entrar como `admin.aromos@ejemplo.cl` al piloto, navegar reportes y exportes.
4. **Respaldo:** `systemctl start talent-tarea@respaldo` → archivo cifrado en el contenedor y en `hdd500`;
   restauración en el CT 116 con conteos iguales.
5. **Vigilancia:** guion de fuerza bruta → bloqueo → `vigilar` → correo en Mailpit.
6. **ZAP:** escaneo rápido → informe en `build/piloto/`.
