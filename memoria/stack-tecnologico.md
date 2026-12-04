# Stack tecnológico

## v2 — SaaS (en construcción, rama `v2-django`)

| Capa | Tecnología | Notas |
|---|---|---|
| Lenguaje | Python 3.13 | |
| Web | Django 6.1 (→ 6.2 LTS antes del piloto, D18) | Apps por dominio; **capa de servicios** separada de las vistas (D16) |
| BD | PostgreSQL 17 | Docker Compose en desarrollo y producción (D14); RLS como segunda capa de aislamiento (D13) |
| Multi-colegio | `ColegioModel` + `ColegioManager` + middleware | Propio; falla sin contexto de colegio ([plan §4](plan-seguridad.md)) |
| Autenticación | Vistas de Django + invitaciones propias + TOTP propio (pyotp, QR con segno) + django-axes 9.1 | Argon2; secreto TOTP cifrado; sin allauth (D22, D23) |
| Vistas | Plantillas de Django + htmx + Bootstrap 5 | Servidos desde el propio dominio, sin CDN (CSP estricta) |
| Cifrado de campo | `cryptography` 51 (MultiFernet) + `CampoCifrado` (`talent/core/cifrado.py`) | Hoy: secreto TOTP. Spec 003: RUT, correos, teléfonos, notas de inasistencia (+ índice ciego HMAC) |
| Excel | openpyxl | Importación en memoria y exportes con neutralización de fórmulas |
| Correo | `MAILERS` de Django 6.1: consola en dev, `locmem` en pruebas, SMTP obligatorio en producción | Invitaciones, recuperación (D25) |
| Pruebas | pytest + pytest-django | Matriz de aislamiento obligatoria |
| Calidad y seguridad | ruff, bandit, pip-audit, detect-secrets/gitleaks | En CI (GitHub Actions) |
| Producción | gunicorn + Caddy (TLS) en Docker | Ver spec 010 |

Versiones exactas fijadas en `uv.lock`.

## v1 — Flask (congelada en el tag `v1-flask`)

Flask 3 + Flask-SQLAlchemy + Flask-Login + Flask-WTF + Jinja/Bootstrap 4/jQuery, SQLite local, pandas/openpyxl. Se
mantiene solo como referencia y fuente de la importación de datos (spec 007). Cómo levantarla:
[guias/desarrollo.md](guias/desarrollo.md).
