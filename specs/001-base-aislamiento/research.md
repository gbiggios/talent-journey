# Research: Base de la plataforma y aislamiento entre colegios

Fecha: 2026-12-04. Versiones verificadas en PyPI ese día.

## R1. Versión de Django

- **Decision:** Django **6.1.x** (6.1.4 vigente). Actualizar a **6.2 LTS** cuando se publique (abril 2027), antes del
  piloto (spec 010).
- **Rationale:** Django 6.x trae soporte nativo de Content Security Policy (middleware + nonce en plantillas), lo que
  evita una dependencia extra para un control central del plan de seguridad (§6). 6.1 tiene soporte de seguridad
  hasta después de que salga 6.2 LTS, así que no hay ventana sin parches.
- **Alternatives considered:** Django 5.2 LTS (soporte hasta 2028, pero sin CSP nativo: exige `django-csp` y migrar
  la configuración al subir de versión); Django 6.0 (más corto el soporte).

## R2. Base de datos en desarrollo y pruebas

- **Decision:** PostgreSQL 17 en Docker Compose para desarrollo y pruebas (D14); las pruebas corren contra Postgres,
  no SQLite.
- **Rationale:** la auditoría inmutable usa un trigger de Postgres y la spec 010 agrega RLS; probar en otro motor
  ocultaría fallos. Desarrollo igual a producción.
- **Alternatives considered:** SQLite para pruebas (más rápido, pero sin triggers ni RLS iguales); Postgres nativo
  de Windows (no es reproducible en CI ni en el servidor).

## R3. Gestión de dependencias

- **Decision:** `uv` con `pyproject.toml` + `uv.lock` (versiones fijadas con hashes). Grupos: principal y `dev`
  (pytest, ruff, bandit, pip-audit, detect-secrets).
- **Rationale:** archivo de bloqueo reproducible (plan §6, dependencias fijadas); `uv` ya se usa en CotizaBot.
- **Alternatives considered:** `pip-tools` (más lento y con dos archivos), Poetry.

## R4. Cómo se implementa el aislamiento (capa 1)

- **Decision:**
  - **Contexto:** el colegio activo vive en una `ContextVar` (`colegio_actual`) que fija el middleware al inicio de
    cada petición y que siempre se limpia al terminar (`try/finally`).
  - **`ColegioModel`:** clase abstracta con `id` UUID (v4) como clave primaria y `colegio` FK NOT NULL indexada.
    - Manager por defecto `objects = ColegioManager()`: filtra por el colegio actual y lanza
      `ColegioNoDefinido` si no hay contexto.
    - Al guardar un objeto nuevo sin colegio, se asigna el del contexto; si no hay contexto, falla.
    - Al guardar un objeto de otro colegio, falla.
    - Segundo manager `sin_aislamiento`, de uso exclusivo para la auditoría de accesos entre colegios y tareas de
      plataforma; su uso fuera de esos módulos lo detecta una prueba.
  - **Obtener un objeto:** helper `obtener_del_colegio_o_404(modelo, pk)`. Si el objeto no está en el colegio
    actual, comprueba con `sin_aislamiento` si existe en otro colegio. Si existe, registra
    `acceso_otro_colegio_denegado`. En ambos casos responde 404.
  - **Pruebas en código fuera de peticiones** (comandos, pruebas): context manager `en_colegio(colegio)`.
- **Rationale:** falla cerrada (plan §4); un solo punto de filtrado; las relaciones inversas también usan el manager
  por defecto, así que heredan el filtro. Las salas **no** se registran en el panel de plataforma (el operador no
  navega datos de colegios, plan §8).
- **Alternatives considered:**
  - `django-tenants` (esquema por colegio): descartado por D13.
  - `django-multitenant`: menos control del modo falla-cerrada.
  - Filtrar en cada vista: es justo el error que el plan quiere evitar.

## R5. Prueba de contrato del aislamiento

- **Decision:** prueba que recorre `apps.get_models()` y falla si un modelo de las apps de dominio (lista explícita
  de apps de colegio) no hereda de `ColegioModel` o no tiene `ColegioManager` como manager por defecto. Una segunda
  prueba busca en el código usos de `sin_aislamiento` fuera de los módulos permitidos.
- **Rationale:** FR-026 / SC-002: agregar una entidad sin aislamiento debe romper CI.

## R6. Matriz de aislamiento y permisos

- **Decision:** fixture con dos colegios (A y B), un administrador y un docente en cada uno, y un usuario con
  membresía en ambos. Prueba parametrizada sobre una **lista declarativa de rutas con identificador**
  (`tests/rutas_con_id.py`). Para cada ruta y método (GET y POST), el usuario de B pidiendo un recurso de A recibe
  404 y la BD no cambia. Si una ruta del `urlconf` con un parámetro `uuid` no está en la lista, la prueba falla.
- **Rationale:** obliga a que cada URL nueva entre en la matriz (constitución, principio VI).

## R7. Modelo de usuario y contraseñas

- **Decision:** modelo de usuario propio desde el inicio (`cuentas.Usuario`, basado en `AbstractBaseUser` +
  `PermissionsMixin`), con `email` como identificador único (normalizado a minúsculas), `nombre`, `is_active`,
  `is_staff` y `is_superuser`. El operador de plataforma es `is_superuser`.
  - Hasher **Argon2** primero (`argon2-cffi`).
  - Validadores: largo mínimo 12, similitud, contraseñas comunes y solo numéricas.
- **Rationale:** cambiar el modelo de usuario después de la primera migración es muy costoso; el email como
  identificador elimina el "usuario = RUT" (A-20). Plan §5.
- **Alternatives considered:** el `User` por defecto con username (habría que migrar después);
  `django-allauth` ya en esta spec (se agrega en la 002 junto con invitaciones y MFA).

## R8. Auditoría inmutable

- **Decision:** modelo `auditoria.Evento` (fuera de `ColegioModel`, porque también registra eventos sin colegio) con
  `id` UUID, `fecha` (UTC), `actor` (FK nullable, `on_delete=PROTECT`), `accion` (catálogo), `recurso_tipo`,
  `recurso_id`, `colegio` (FK nullable), `ip` y `resultado` (ok/denegado/error), más `detalle` JSON acotado **sin
  datos personales**. Para logins fallidos se guarda un HMAC del correo intentado, nunca el correo.
  - **Inmutabilidad, capa 1:** el modelo lanza error en `save()` sobre un registro existente y en `delete()`; el
    panel de plataforma lo muestra en solo lectura.
  - **Inmutabilidad, capa 2:** trigger de Postgres (migración `RunSQL`) que rechaza `UPDATE` y `DELETE` sobre la
    tabla.
  - **Captura:** señales `user_logged_in`, `user_logged_out` y `user_login_failed`; servicio
    `registrar_evento(...)` llamado desde los servicios de dominio y el middleware; `LogEntry` del admin para los
    cambios del operador más un evento propio.
- **Rationale:** FR-017–FR-019, plan §8.

## R9. Cabeceras y CSP

- **Decision:**
  - CSP nativa de Django 6: `default-src 'self'`; `script-src 'self'` con nonce; `style-src 'self'`;
    `img-src 'self' data:`; `frame-ancestors 'none'`; `form-action 'self'`; `base-uri 'none'`;
    `object-src 'none'`.
  - htmx y Bootstrap 5 **vendorizados** en `static/vendor/` con su versión en el nombre.
  - htmx con `includeIndicatorStyles: false` (configurado por meta tag) para no inyectar estilos en línea; sin
    `hx-on` (evaluaría código).
  - El token CSRF va en `hx-headers` del `<body>`.
  - Ajustes de Django: `SECURE_HSTS_SECONDS=31536000` (solo en producción), `SECURE_SSL_REDIRECT`,
    `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SAMESITE="Lax"`,
    `X_FRAME_OPTIONS="DENY"`, `SECURE_REFERRER_POLICY="same-origin"`, `SECURE_CROSS_ORIGIN_OPENER_POLICY`.
  - Cabecera `Permissions-Policy` por un middleware pequeño propio.
- **Rationale:** FR-020/FR-021, plan §6. Sin CDN, la CSP queda en `'self'`.
- **Versiones a vendorizar:** las vigentes al implementar (se anotan en `static/vendor/VERSIONS.md` con la URL y el
  hash SHA-384).

## R10. Errores, mensajes y logging

- **Decision:**
  - `handler403`, `handler404` y `handler500` con plantillas propias en español.
  - `CSRF_FAILURE_VIEW` propio ("El formulario venció; recarga la página").
  - Mensajes con el framework de mensajes de Django, mostrados en el layout base.
  - Logging a stdout con nivel por variable de entorno; un filtro de logging enmascara correos y RUT por si se
    cuelan.
  - Nada de `print`.
- **Rationale:** FR-022–FR-024, A-60/A-61 de la auditoría v1.

## R11. Verificación continua (CI)

- **Decision:** GitHub Actions en cada push y PR, con un servicio Postgres 17. Pasos:
  1. `uv sync --locked`;
  2. `ruff check`;
  3. `pytest`;
  4. `bandit -r` sobre el código de la app;
  5. `pip-audit` sobre el lock exportado;
  6. `detect-secrets scan` comparado contra un baseline versionado (`.secrets.baseline`, que ya incluye los hashes
     de los manifiestos de Spec Kit como falsos positivos auditados);
  7. `manage.py makemigrations --check --dry-run`;
  8. `manage.py check --deploy --fail-level WARNING` con los settings de producción y variables de entorno ficticias.
- **Rationale:** FR-025, plan §12. La protección de push de secretos de GitHub se activa en el repo (paso manual,
  en el quickstart).

## R12. Dónde vive la v2 en el repo

- **Decision:** en la rama `v2-django` se **retira el código de la v1** (Flask). La v1 queda intacta en el tag
  `v1-flask` y en `main` hasta la fusión. `memoria/`, `specs/`, `.specify/`, `.claude/` y `docs/` se mantienen.
- **Rationale:** mantener dos aplicaciones en la misma raíz confunde herramientas (pytest, ruff, CI) y personas; el
  tag conserva la v1 completa y la importación desde la v1 (spec 007) lee su base SQLite, no su código.
- **Ajuste a la spec:** la suposición "la v1 convive en el repositorio" se precisa como "la v1 queda disponible en el
  tag `v1-flask`".

## R13. Datos de demostración

- **Decision:** comando `manage.py datos_demo` que crea dos colegios ficticios ("Colegio Los Aromos" y "Colegio
  Altamira"), un administrador y un docente por colegio, un usuario con membresía en ambos, y salas. Usa solo nombres
  y correos sintéticos (`@ejemplo.cl`, dominio reservado para ejemplos). Las contraseñas salen de
  `DEMO_PASSWORD`, o se generan y se imprimen una sola vez.
- **Rationale:** FR-027, D07, plan §2.7.
