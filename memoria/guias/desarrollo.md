# Guía de desarrollo

> Esta guía es de la **v1 Flask** (tag `v1-flask`). La guía de la v2 (Django + Docker Compose) se escribe en la
> spec 001. Para levantar la v1: `git checkout v1-flask` (o un `git worktree` aparte).

## Levantar la app

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env          # completar SECRET_KEY (y DEMO_ADMIN_PASSWORD si se quiere fija)
python seed.py                  # crea instance/talent_journey.db con datos de demo; --reset para recargar
python run.py                   # http://127.0.0.1:5000 (con FLASK_DEBUG=1 en .env: debug + recarga)
```

Usuarios de demo: `admin` con `DEMO_ADMIN_PASSWORD` (o la clave que imprime `seed.py`); docentes `11111111-1`,
`22222222-2`, `33333333-3` con su RUT como clave. `11111111-1` tiene Orquesta y Coro.

## Variables de entorno (`.env`, no se versiona)

| Variable | Uso |
|---|---|
| `SECRET_KEY` | Obligatoria. `python -c "import secrets; print(secrets.token_hex(32))"` |
| `SQLALCHEMY_DATABASE_URI` | Opcional; vacío = SQLite en `instance/` |
| `DEMO_ADMIN_PASSWORD` | Clave del admin que crea `seed.py`; vacío = aleatoria |
| `WTF_CSRF_ENABLED` | `True` siempre salvo pruebas puntuales |
| `FLASK_DEBUG` | `1` en desarrollo |
| `MAIL_USERNAME`, `MAIL_PASSWORD` | Opcionales (aviso de clase suspendida) |

Las variables del proceso ganan sobre `.env`: útil para apuntar pruebas a una BD desechable
(`SQLALCHEMY_DATABASE_URI=sqlite:///C:/ruta/temporal/prueba.db`).

## Probar flujos

- Hasta la Spec 001 las pruebas eran scripts con `app.test_client()`. Desde la 001 van en `tests/` con `pytest`.
- Con CSRF activo: el token del login está en `name="csrf_token" value=...`; ya logueado, en
  `<meta name="csrf-token" content=...>` de cualquier página. Se envía como campo `csrf_token` o header `X-CSRFToken`.
- **Ojo:** `seed.py` escribe directo en la BD, así que una pantalla con datos no prueba que el flujo de creación
  funcione. Probar siempre creando desde la UI/POST real.
- En la consola de Windows usar `PYTHONIOENCODING=utf-8` para imprimir tildes.

## Capturas del README

Playwright con el Edge instalado (sin descargar navegadores): `pip install playwright` en el venv y
`p.chromium.launch(channel="msedge")`, viewport 1440×900. Las capturas van en `docs/capturas/`.

## Antes de publicar

- `git ls-files | xargs .venv\Scripts\detect-secrets scan` sin hallazgos (nunca contraseñas ni URLs con `usuario:clave`
  en el código, ni de ejemplo).
- Nada de RUTs o datos reales de personas en el repo.
- Commits sin línea `Co-Authored-By` de IA (D09).
