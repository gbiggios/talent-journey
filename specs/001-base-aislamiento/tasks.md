---
description: "Tareas de la spec 001"
---

# Tasks: Base de la plataforma y aislamiento entre colegios

**Input**: `specs/001-base-aislamiento/` (plan, spec, research, data-model, contracts, quickstart)

**Tests**: obligatorios por la constitución (principio VI). Cada historia trae sus pruebas.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: puede hacerse en paralelo (archivos distintos, sin dependencias).
- **[Story]**: historia de usuario (US1–US5).

## Phase 1: Setup

- [ ] T001 Retirar el código de la v1 de la rama (`app/`, `config.py`, `run.py`, `seed.py`, `requirements.txt`, `data/`, `docs/capturas` de la v1 se conserva) y actualizar `.gitignore` para Django/uv (research R12)
- [ ] T002 Crear `pyproject.toml` con uv (Python 3.13, Django 6.1, psycopg[binary] 3, argon2-cffi, django-htmx; grupo dev: pytest, pytest-django, ruff, bandit, pip-audit, detect-secrets) y generar `uv.lock`
- [ ] T003 [P] Crear `docker-compose.yml` con el servicio `db` (postgres:17, volumen con nombre, puerto solo en 127.0.0.1) y `.env.example` sin valores
- [ ] T004 [P] Configurar ruff, pytest (`DJANGO_SETTINGS_MODULE=config.settings.test`) y bandit en `pyproject.toml`
- [ ] T005 Crear el proyecto: `manage.py`, `config/settings/{base,dev,test,prod}.py`, `config/urls.py`, `config/wsgi.py`, `config/asgi.py`, paquete `talent/` con las apps `core`, `cuentas`, `colegios`, `auditoria`, `catalogos`
- [ ] T006 [P] Vendorizar Bootstrap 5 y htmx 2 en `static/vendor/` con `VERSIONS.md` (versión, URL, SHA-384)

## Phase 2: Foundational (bloquea todas las historias)

- [ ] T007 `talent/cuentas/models.py`: `Usuario` con email, `UsuarioManager`, `AUTH_USER_MODEL`, Argon2 primero y validadores (mínimo 12) en `config/settings/base.py`
- [ ] T008 `talent/colegios/models.py`: `Colegio` y `Membresia` (data-model.md)
- [ ] T009 `talent/colegios/contexto.py`: `ContextVar` `colegio_actual`, `ColegioNoDefinido`, context manager `en_colegio()`
- [ ] T010 `talent/colegios/models.py`: `ColegioModel` abstracto con UUID, `ColegioManager` falla-cerrada, manager `sin_aislamiento` y reglas de `save()`
- [ ] T011 `talent/auditoria/models.py` + `services.py`: `Evento`, catálogo de acciones, `registrar_evento()`, inmutabilidad en el modelo y migración `RunSQL` con el trigger contra UPDATE/DELETE
- [ ] T012 `talent/colegios/middleware.py`: fija el contexto desde la sesión validando la membresía vigente en cada petición; lo limpia en `finally`; redirige a elegir colegio o a "sin acceso"
- [ ] T013 [P] `talent/colegios/permisos.py`: decorador `requiere_rol()` (403 + evento `acceso_rol_denegado`) y helper `obtener_del_colegio_o_404()` (404 + evento `acceso_otro_colegio_denegado`)
- [ ] T014 [P] `talent/core/`: vistas de error 403/404/500 y `csrf_failure`, middleware `Permissions-Policy`, filtro de logging que enmascara correos y RUT; configuración de CSP nativa, cabeceras y logging en settings
- [ ] T015 `templates/base.html` (Bootstrap, htmx con meta config, `hx-headers` CSRF, mensajes, nonce) + `templates/errores/*.html`
- [ ] T016 Migraciones iniciales de todas las apps
- [ ] T017 `tests/conftest.py`: fixtures de colegios A y B, admin y docente por colegio, usuario en ambos, cliente con `enforce_csrf_checks` y helper para hacer POST con token

## Phase 3: US1: Trabajar solo con los datos de mi colegio (P1) 🎯 MVP

**Goal**: un administrador gestiona las salas de su colegio. **Independent test**: crear, renombrar, desactivar y reactivar desde la UI y ver solo las propias.

- [ ] T018 [P] [US1] Tests en `tests/test_salas.py`: lista solo del colegio, crear, renombrar, desactivar/reactivar (con y sin htmx), duplicado por normalización con mensaje junto al campo, mismo nombre en otro colegio permitido, docente → 403, mensajes de éxito
- [ ] T019 [US1] `talent/catalogos/models.py`: `Sala(ColegioModel)` con `nombre_normalizado` y restricción única (`colegio`, `nombre_normalizado`)
- [ ] T020 [US1] `talent/catalogos/services.py`: crear, renombrar, desactivar y reactivar (validación de duplicado + `IntegrityError` → error de formulario, auditoría)
- [ ] T021 [US1] `talent/catalogos/forms.py` + `views.py` + `urls.py` (contrato `contracts/rutas.md`)
- [ ] T022 [US1] Plantillas `templates/catalogos/salas/{lista,form,_fila}.html` y panel `templates/colegios/panel.html` con el nombre del colegio y accesos por rol

## Phase 4: US2: Nadie alcanza datos de otro colegio (P1)

**Goal**: aislamiento verificado. **Independent test**: la matriz da 404 en todas las rutas con id y la BD no cambia.

- [ ] T023 [P] [US2] `tests/rutas_con_id.py` con la lista declarativa y `tests/test_aislamiento.py`:
  - el manager falla sin contexto;
  - `save()` rechaza objetos de otro colegio;
  - prueba de contrato (modelos de apps de colegio heredan `ColegioModel`);
  - toda ruta con `uuid` está en la lista;
  - matriz GET/POST otro colegio → 404 y sin cambios;
  - el evento `acceso_otro_colegio_denegado` se registra;
  - `sin_aislamiento` solo se usa en los módulos permitidos.
- [ ] T024 [US2] Ajustar la implementación hasta que la matriz y el contrato pasen

## Phase 5: US3: Elegir el colegio activo (P2)

- [ ] T025 [P] [US3] Tests en `tests/test_colegio_activo.py`:
  - entra directo con una membresía, elige con varias, cambia de colegio;
  - elegir un colegio ajeno → 403 + evento;
  - sin membresías vigentes → mensaje;
  - colegio suspendido o membresía desactivada con sesión abierta → pierde el acceso en la siguiente petición.
- [ ] T026 [US3] `talent/colegios/views.py` + `urls.py` + `templates/colegios/elegir.html`: elegir y cambiar colegio (POST con CSRF), con eventos `colegio_elegido`, `colegio_cambiado` y `colegio_eleccion_denegada`
- [ ] T027 [US3] `talent/cuentas/views.py` + `templates/cuentas/entrar.html`: login con email (mensaje genérico), logout por POST, redirección según membresías; señales de login/logout/fallido → auditoría (HMAC del correo en los fallidos)

## Phase 6: US4: Operar la plataforma y auditar (P2)

- [ ] T028 [P] [US4] Tests en `tests/test_auditoria.py`:
  - eventos de FR-017 con los campos de FR-018;
  - no se puede editar ni borrar un `Evento` (modelo y trigger);
  - el panel de plataforma solo admite `is_superuser`;
  - la auditoría es de solo lectura en el panel;
  - las salas no están registradas en el panel.
- [ ] T029 [US4] `admin.py` de `cuentas`, `colegios` y `auditoria`: gestión de colegios, usuarios y membresías; auditoría en solo lectura; eventos `plataforma_*`; `ADMIN_URL` desde el entorno; admin restringido a superusuarios
- [ ] T030 [US4] Comando `manage.py datos_demo` con datos sintéticos (`@ejemplo.cl`) y claves desde `DEMO_PASSWORD` o generadas

## Phase 7: US5: Mensajes claros y errores en español (P3)

- [ ] T031 [P] [US5] Tests en `tests/test_seguridad.py`:
  - páginas 403/404/500/CSRF en español y sin trazas;
  - cabeceras CSP (sin `unsafe-inline`), `X-Frame-Options`, `Referrer-Policy` y `Permissions-Policy`;
  - formulario inválido conserva lo escrito;
  - recursos estáticos solo del propio dominio.
- [ ] T032 [P] [US5] Tests en `tests/test_logging.py`: el filtro enmascara correos y RUT
- [ ] T033 [US5] Ajustes de traducción y mensajes (`LANGUAGE_CODE="es-cl"`, `TIME_ZONE="America/Santiago"`)

## Phase 8: Polish y verificación continua

- [ ] T034 `.github/workflows/ci.yml`:
  - servicio Postgres 17;
  - `uv sync --locked`, ruff, pytest, bandit y pip-audit;
  - detect-secrets contra `.secrets.baseline`;
  - `makemigrations --check`;
  - `check --deploy --fail-level WARNING` con settings de producción.
- [ ] T035 Generar y auditar `.secrets.baseline` (marcar los hashes de los manifiestos de Spec Kit como falsos positivos)
- [ ] T036 Ejecutar todo el bloque de pruebas automáticas del quickstart en local y dejarlo en verde
- [ ] T037 Ejecutar el guion manual del quickstart en el navegador; capturas en `build/capturas/`
- [ ] T038 Actualizar `README.md` (v2 en construcción, cómo levantar), `memoria/guias/desarrollo-v2.md`, `memoria/estado-actual.md`, `memoria/historial.md`, `memoria/roadmap.md` y `memoria/README.md`

## Dependencies & Execution Order

- Setup (T001–T006) → Foundational (T007–T017) → historias.
- US1 (T018–T022) es el MVP.
- US2 (T023–T024) depende de US1, porque usa las rutas de salas.
- US3 (T025–T027) depende solo de Foundational; el login (T027) se necesita para el guion manual de todas las
  historias.
- US4 (T028–T030) depende de Foundational.
- US5 (T031–T033) depende de Foundational.
- Polish al final.

## Parallel Example

- Tras Foundational, en paralelo:
  - los tests T018, T025, T028 y T031–T032 (archivos distintos);
  - T013 y T014 (`permisos.py` y `core/`).

## Implementation Strategy

1. Setup + Foundational.
2. US1 + US2: salas aisladas, verificadas por la matriz. **Primer punto de validación.**
3. US3 (login y colegio activo), US4 (operador y auditoría), US5 (errores).
4. CI y guion manual. La spec se cierra solo con CI en verde y el quickstart ejecutado.
