# Implementation Plan: Base de la plataforma y aislamiento entre colegios

**Branch**: `v2-django` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-base-aislamiento/spec.md`

## Summary

Crear el proyecto Django de la v2 con:
- **multi-colegio con aislamiento falla-cerrada** (`ColegioModel` + `ColegioManager` + `ContextVar` fijada por un
  middleware que valida la membresía en cada petición);
- usuario propio con email y Argon2;
- auditoría inmutable (aplicación + trigger de Postgres);
- CSP nativa de Django 6 y demás cabeceras;
- páginas de error en español;
- CI con pruebas, matriz de aislamiento, prueba de contrato y escáneres de seguridad.

Salas es la primera entidad por colegio, con interfaz completa, para probar el patrón de punta a punta. Decisiones
técnicas en [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: Django 6.1, psycopg 3, argon2-cffi, django-htmx; htmx y Bootstrap 5 vendorizados.
Desarrollo: pytest + pytest-django, ruff, bandit, pip-audit, detect-secrets.

**Storage**: PostgreSQL 17 (Docker Compose)

**Testing**: pytest + pytest-django contra Postgres; `django.test.Client` con CSRF real (`enforce_csrf_checks=True`)

**Target Platform**: servidor Linux en contenedores (producción en la spec 010); desarrollo en Windows con Postgres en
Docker

**Project Type**: aplicación web server-rendered (monolito Django)

**Performance Goals**: páginas < 300 ms p95 en desarrollo con datos demo; sin metas de carga en esta spec

**Constraints**:
- aislamiento falla-cerrada;
- CSP sin `unsafe-inline` y sin CDN;
- ningún dato personal en logs;
- todo en español;
- `check --deploy` limpio.

**Scale/Scope**: piloto de 1–3 colegios; 5 entidades; unas 12 rutas

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Cómo lo cumple el plan | Estado |
|---|---|---|
| I. Aislamiento entre colegios | `ColegioModel`/`ColegioManager` que fallan sin contexto; middleware que valida la membresía; 404 para recursos ajenos; matriz de aislamiento y prueba de contrato en CI (R4–R6) | ✅ |
| II. Datos de menores | Aún no hay datos de NNA. Auditoría sin datos personales, logging con filtro, datos demo sintéticos, base lista para cifrado (spec 003) | ✅ |
| III. Seguro por defecto | Argon2, clave ≥ 12, CSP nativa, cabeceras, CSRF en htmx, panel de plataforma en ruta no predecible, `check --deploy` en CI, baseline de secretos. MFA e invitaciones en la spec 002 (fuera de alcance declarado) | ✅ |
| IV. Flujos de punta a punta | Salas con interfaz completa; el guion del quickstart crea todo desde la UI | ✅ |
| V. Integridad | Unicidad por colegio en la BD; desactivar en vez de borrar; FK `PROTECT` | ✅ |
| VI. Pruebas reales | pytest con CSRF real; casos de otro colegio, otro rol y sin sesión; CI que bloquea | ✅ |
| VII. Migraciones | Migraciones desde el inicio; `makemigrations --check` en CI | ✅ |
| VIII. Mensajes en español | Mensajes de Django en el layout; páginas 403/404/500/CSRF propias; `LANGUAGE_CODE="es-cl"` | ✅ |
| IX. Guiado por specs | Esta spec; STRIDE abajo; controles del plan de seguridad mapeados | ✅ |
| X. Simplicidad server-rendered | Plantillas + htmx + Bootstrap vendorizados; lógica en `services.py` | ✅ |

**Post-diseño (Phase 1):** sin violaciones. Complexity Tracking vacío.

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación en esta spec |
|---|---|---|
| **S**poofing | Fuerza bruta o robo de sesión | Argon2, claves ≥ 12, cookies `Secure`/`HttpOnly`/`SameSite`, rotación del ID de sesión al entrar. Bloqueo por intentos y MFA → spec 002 (riesgo aceptado temporalmente: solo hay entorno local) |
| **T**ampering | Alterar el ID de una sala de otro colegio o el colegio activo en la petición | El manager filtra por el colegio de la membresía validada; `save()` rechaza objetos de otro colegio; elegir colegio valida la membresía; CSRF en todo POST |
| **R**epudiation | Un usuario niega haber cambiado algo | Auditoría inmutable con actor, IP y resultado; trigger de Postgres contra UPDATE/DELETE |
| **I**nformation disclosure | Ver datos de otro colegio; filtrar datos por errores o logs | Falla cerrada; 404 indistinguible; UUID; páginas de error sin trazas; filtro de logging; `DEBUG=False` en producción |
| **D**enial of service | Abusar del login (Argon2 es costoso) | Límite de tasa en el proxy y django-axes → spec 002 y 010 (anotado como riesgo) |
| **E**levation of privilege | Un docente gestiona salas; un usuario entra al panel de plataforma | Decorador de rol por vista (403); panel solo para `is_superuser`, en ruta secreta; prueba de acceso por rol |

## Project Structure

### Documentation (this feature)

```text
specs/001-base-aislamiento/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/rutas.md
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
manage.py
pyproject.toml / uv.lock
docker-compose.yml          # servicio db (Postgres 17)
.env.example
.secrets.baseline
.github/workflows/ci.yml
config/
├── settings/
│   ├── base.py             # común: apps, seguridad, CSP, i18n, logging
│   ├── dev.py
│   ├── test.py
│   └── prod.py             # HSTS, SSL redirect, cookies seguras
├── urls.py                 # handlers de error, ADMIN_URL
├── wsgi.py / asgi.py
talent/
├── core/                   # vistas de error, middleware Permissions-Policy, filtro de logging, csrf_failure
├── cuentas/                # Usuario (email), login/logout, señales → auditoría
├── colegios/               # Colegio, Membresia, ColegioModel, contexto, middleware, elegir colegio, requiere_rol
├── auditoria/              # Evento inmutable, registrar_evento(), admin solo lectura, trigger
└── catalogos/              # Sala: models, services, forms, views, urls
templates/
├── base.html               # layout Bootstrap 5, mensajes, hx-headers CSRF, nonce
├── errores/{403,404,500,csrf}.html
├── cuentas/entrar.html
├── colegios/{elegir,panel}.html
└── catalogos/salas/{lista,form,_fila}.html
static/
├── vendor/                 # bootstrap-5.x, htmx-2.x, VERSIONS.md
├── css/app.css
└── js/app.js
tests/
├── conftest.py             # colegios A/B, usuarios por rol, cliente con CSRF
├── rutas_con_id.py         # lista declarativa de la matriz
├── test_aislamiento.py     # manager falla-cerrada, contrato, matriz, uso de sin_aislamiento
├── test_colegio_activo.py
├── test_salas.py
├── test_auditoria.py
├── test_seguridad.py       # cabeceras, CSP, panel de plataforma, errores en español
└── test_logging.py
```

**Structure Decision**: monolito Django con el paquete `talent/` (apps de dominio) y `config/` (proyecto). El código
Flask de la v1 se retira de esta rama (research R12).

## Complexity Tracking

Sin violaciones que justificar.
