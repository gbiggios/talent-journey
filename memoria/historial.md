# Historial

Lo más nuevo arriba. Cada entrada: qué se hizo, cómo se verificó y qué quedó pendiente.

## 2026-12-04 — Spec 001 (v2): Base Django y aislamiento ✅

Spec: [`specs/001-base-aislamiento/`](../specs/001-base-aislamiento/spec.md).

**Hecho**
- **Proyecto:** Django 6.1 + Postgres 17 (Docker Compose) + uv. El código Flask se retiró de la rama (D19).
- **Usuario propio:** entra con correo (sin distinguir mayúsculas), hash Argon2 y clave de 12 caracteres como mínimo.
- **Colegios y membresías:**
  - `Colegio` (estado, plan y límites) y `Membresia` (rol por colegio);
  - `ColegioModel` + `ColegioManager`, que **falla sin colegio en contexto**;
  - middleware que revalida la membresía en cada petición;
  - `obtener_del_colegio_o_404` audita los intentos entre colegios.
- **Salas** con interfaz completa: crear, renombrar, desactivar y reactivar (htmx), con unicidad normalizada por
  colegio.
- **Auditoría inmutable:** el modelo la protege y un trigger de Postgres rechaza UPDATE, DELETE y TRUNCATE. Los
  logins fallidos se guardan con un HMAC del correo, nunca el correo en claro.
- **Panel de plataforma:** solo para el operador, en una ruta secreta, con la auditoría en solo lectura y las salas
  sin registrar. Los cambios del operador quedan auditados.
- **Protecciones del navegador:** CSP nativa con nonce, `Permissions-Policy` y demás cabeceras; frontend vendorizado
  (D21).
- **Errores y registros:** páginas 403/404/500/CSRF en español; filtro de logging que enmascara correos y RUT.
- **CI:** ruff, pytest, migraciones, `check --deploy`, bandit, pip-audit y detect-secrets con una baseline auditada.
  Las claves de CI se generan al azar en cada ejecución (D20).

**Verificado**
- **55 pruebas** pytest con CSRF real, que incluyen:
  - la matriz de aislamiento (todas las rutas con UUID, en GET y POST, como usuario de otro colegio → 404 sin cambios
    y con evento);
  - la prueba de contrato de modelos;
  - el control de uso de `sin_aislamiento`.
- **Prueba de mutación:** al quitar el filtro de colegio, la matriz falla en las 4 rutas.
- `ruff`, `bandit`, `pip-audit` (sin vulnerabilidades), `detect-secrets`, `makemigrations --check` y
  `check --deploy` en verde.
- **CI de GitHub Actions:** el primer run (Postgres 17 efímero, claves aleatorias) pasó todos los pasos.
- **Navegador real** (Edge + Playwright, `DEBUG=0`): 14/14 checks del guion del quickstart, 0 violaciones de CSP,
  y panel de plataforma con la auditoría poblada. Capturas en `build/capturas/` (local).
- **Bugs atrapados por las pruebas y corregidos:**
  - el login distinguía mayúsculas en el correo;
  - cerrar sesión no redirigía al login;
  - un POST vacío no mostraba el error del formulario.

**Pendiente**
- MFA, bloqueo por intentos, invitaciones y recuperación de clave (spec 002).
- Activar *Push protection* en el repo.

## 2026-12-04 — Rescate y publicación (antes de Spec Kit)

**Hecho**
- Clonado el repo original, base en `master` (D01). Fuera del repo: `venv/` (~21 mil archivos), `__pycache__`, `.env`.
- Configuración por `.env` + SQLite local (D02, D03); `requirements.txt` en UTF-8 solo con lo usado; `seed.py` con un
  año escolar de demo (4 talleres, 3 docentes, 24 estudiantes, clases semanales marzo→hoy, planificaciones).
- Eliminado código muerto: carpetas `backup/`, 13 plantillas sin uso, módulo `gestion_bitacora`, rutas sin enlaces,
  scripts de `Utilites/` (tenían RUTs reales).
- Reparado: jQuery/Bootstrap cargaban después del JS de cada vista (modales y AJAX no funcionaban); CSRF faltante en
  Tomar asistencia, Perfiles y AJAX; Perfiles (500 tras guardar, validaciones); carga de estudiantes por taller (AJAX);
  editar taller y carga Excel solo POST; cambiar contraseña (plantilla inexistente); suspender clase sin correo
  configurado (500); justificación vacía mostraba "None"; informe general (año fijo 2024, meses en inglés, Excel que
  no promediaba el mes, "—" en meses sin clases).
- Seguridad: `/admin` completo solo para admin (D05); control por propiedad del docente (D06); sin sesión → login.
- Publicado como `github.com/gbiggios/talent-journey` (D04, D07, D08) con README y 6 capturas (`docs/capturas/`).

**Verificado**
- Pruebas con `app.test_client()` y CSRF real: las 48 rutas de `/admin` dan 403 al docente y redirigen al login sin
  sesión; perfiles, editar taller, carga Excel, AJAX de estudiantes, tomar asistencia y control por propiedad.
- Recorrido de enlaces de todas las páginas sin errores 500.
- Clon limpio siguiendo el README: crea la BD y entra con la clave generada. `detect-secrets` sin hallazgos.

**Pendiente**
- Las pruebas de ese día eran scripts sueltos (no versionados): pasarlas a `pytest` en la Spec 001.
- Todo lo de la [auditoría](auditoria-2026-12.md).
