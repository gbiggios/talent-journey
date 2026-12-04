# Stack tecnológico

## v2 — SaaS (en construcción, rama `v2-django`)

| Capa | Tecnología | Notas |
|---|---|---|
| Lenguaje | Python 3.13 | |
| Web | Django 5.x | Apps por dominio; **capa de servicios** separada de las vistas (D16) |
| BD | PostgreSQL 16+ | Docker Compose en desarrollo y producción (D14); RLS como segunda capa de aislamiento (D13) |
| Multi-colegio | `ColegioModel` + `ColegioManager` + middleware | Propio; falla sin contexto de colegio ([plan §4](plan-seguridad.md)) |
| Autenticación | django-allauth (invitaciones, recuperación, MFA TOTP) + django-axes | Hash Argon2 |
| Vistas | Plantillas de Django + htmx + Bootstrap 5 | Servidos desde el propio dominio, sin CDN (CSP estricta) |
| Cifrado de campo | `cryptography` (Fernet/MultiFernet) + índice ciego HMAC | RUT, correos, teléfonos, notas de inasistencia |
| Excel | openpyxl | Importación en memoria y exportes con neutralización de fórmulas |
| Correo | SMTP configurable | Invitaciones, recuperación, avisos |
| Pruebas | pytest + pytest-django | Matriz de aislamiento obligatoria |
| Calidad y seguridad | ruff, bandit, pip-audit, detect-secrets/gitleaks | En CI (GitHub Actions) |
| Producción | gunicorn + Caddy (TLS) en Docker | Ver spec 010 |

Las versiones exactas se fijan en la spec 001 (con archivo de bloqueo).

## v1 — Flask (congelada en el tag `v1-flask`)

Flask 3 + Flask-SQLAlchemy + Flask-Login + Flask-WTF + Jinja/Bootstrap 4/jQuery, SQLite local, pandas/openpyxl. Se
mantiene solo como referencia y fuente de la importación de datos (spec 007). Cómo levantarla:
[guias/desarrollo.md](guias/desarrollo.md).
