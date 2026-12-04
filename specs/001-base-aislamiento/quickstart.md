# Quickstart / guion de verificación: spec 001

## Requisitos

- Docker Desktop corriendo (Postgres 17 por Docker Compose).
- `uv` instalado.
- Copiar `.env.example` a `.env` y completar:
  - `DJANGO_SECRET_KEY`;
  - `POSTGRES_PASSWORD`;
  - `ADMIN_URL`;
  - opcional `DEMO_PASSWORD`.

## Levantar

```bash
docker compose up -d db
uv sync
uv run python manage.py migrate
uv run python manage.py datos_demo        # colegios, usuarios y salas ficticios
uv run python manage.py runserver         # http://127.0.0.1:8000
```

## Pruebas automáticas (lo mismo que corre CI)

```bash
uv run ruff check .
uv run pytest                                   # incluye la matriz de aislamiento y la prueba de contrato
uv run bandit -q -r talent -c pyproject.toml
uv run python manage.py makemigrations --check --dry-run
DJANGO_SETTINGS_MODULE=config.settings.prod <variables ficticias> uv run python manage.py check --deploy --fail-level WARNING
uv run detect-secrets scan --baseline .secrets.baseline
uv export --no-dev --format requirements-txt | uv run pip-audit -r /dev/stdin --strict
```

**Esperado:** todo en verde.

## Guion manual (en el navegador)

1. **Aislamiento (US1, US2):**
   - Entrar como la administradora del Colegio Los Aromos → ve solo sus salas.
   - Crear "Laboratorio", renombrarla y desactivarla: ve un mensaje cada vez.
   - Copiar la URL de edición.
   - Entrar como el administrador del Colegio Altamira y pegar esa URL → página "no encontrado" en español.
2. **Duplicados (US1-4):**
   - En Los Aromos, crear " gimnasio " cuando ya existe "Gimnasio" → error junto al campo.
   - En Altamira, crear "Gimnasio" → se crea.
3. **Colegio activo (US3):**
   - Entrar con el usuario que está en ambos colegios → pide elegir.
   - Elegir uno, luego cambiar al otro → cambian las salas visibles.
4. **Rol (US1-5):** entrar como docente → "Salas" no aparece y `/salas/` da la página "sin permiso".
5. **Suspensión (US3-6):** el operador suspende Altamira en el panel de plataforma → los usuarios de Altamira, en su
   siguiente clic, ven "sin acceso".
6. **Auditoría (US4):** el operador abre la auditoría y ve:
   - los logins, incluido uno fallido;
   - el cambio de colegio y las acciones sobre salas;
   - el 404 entre colegios;
   - el cambio de estado del colegio.

   Intenta editar o borrar un evento → no es posible.
7. **Errores (US5):**
   - Dejar un formulario abierto, borrar la cookie CSRF y enviar → página "el formulario venció" en español.
   - Visitar `/no-existe/` → página 404 propia.
8. **Cabeceras:** en las herramientas del navegador, la respuesta trae `Content-Security-Policy` (sin
   `unsafe-inline`), `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` y `Permissions-Policy`. La consola no
   muestra violaciones de CSP.

## Paso manual único en GitHub

Settings → Code security → activar **Secret scanning** y **Push protection** en `talent-journey`.
