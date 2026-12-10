# Guía de desarrollo — v2 (Django)

## Levantar

```bash
cp .env.example .env              # completar los valores aleatorios (ver comentarios del archivo)
uv run python manage.py generar_llave_cifrado   # pegar el resultado en CIFRADO_LLAVES
docker compose up -d db           # Postgres 17 en 127.0.0.1:5433
uv sync                           # usa el Python 3.13 gestionado por uv (.python-version)
uv run python manage.py migrate
uv run python manage.py datos_demo
uv run python manage.py runserver
```

**Usuarios de demo** (todos con `DEMO_PASSWORD`):

| Correo | Rol |
|---|---|
| `admin.aromos@ejemplo.cl` | Admin del Colegio Los Aromos |
| `docente.aromos@ejemplo.cl` | Docente del Colegio Los Aromos |
| `admin.altamira@ejemplo.cl` | Admin del Colegio Altamira |
| `docente.altamira@ejemplo.cl` | Docente del Colegio Altamira |
| `monitor@ejemplo.cl` | Docente en ambos colegios |

`datos_demo` también crea, en cada colegio, el año 2026 activo con talleres, horarios y estudiantes inscritos (sin
RUT ni correo, D30), sus feriados y vacaciones, todas las clases del año y la asistencia de las clases pasadas
(la última semana queda pendiente, para probar "Pasar lista"), planificaciones de marzo a diciembre en todos
los estados, bitácoras en una de cada tres clases con asistencia y dos estudiantes de Los Aromos bajo el 75 %
(para las alertas de la spec 006). Es idempotente: si el colegio ya tiene años no toca
sus catálogos, y si ya tiene clases no toca su calendario.

**Operador de plataforma:** se crea a mano con `uv run python manage.py createsuperuser` (en la base de
desarrollo ya existe `operador@ejemplo.cl` con la `DEMO_PASSWORD`). Entra por `http://127.0.0.1:8000/<ADMIN_URL>/`,
no por `/entrar/` (no tiene colegio). Desde la ficha de un colegio activo puede "Iniciar modo soporte".

**Contrato:** un colegio nuevo debe aceptarlo al entrar su administradora; `datos_demo` lo deja aceptado en los
colegios demo.

**Verificación en dos pasos en desarrollo:**
- Administradoras y operador deben configurarla al entrar.
- Sirve cualquier app TOTP, o un código generado con la clave que muestra la página:
  `uv run --with pyotp python -c "import pyotp; print(pyotp.TOTP('CLAVE').now())"`.
- Para volver a configurarla: acción "Restablecer la verificación en dos pasos" en Usuarios del panel de
  plataforma, o borrar el `DispositivoTOTP` desde `manage.py shell`.

**Correos en desarrollo:** se imprimen en la consola del servidor, codificados en *quoted-printable*: las líneas
largas se cortan con `=` al final. Para copiar un enlace, unir esas líneas.

**Bloqueo por intentos:** si te bloqueas probando, `uv run python manage.py axes_reset`.

- Si Docker Desktop no está corriendo:
  `Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"` y esperar a que `docker info` responda.
- **Sin Docker (PC sin virtualización, D46):** la base corre en el mini PC, CT 116 `talent-db` (PostgreSQL 17,
  `10.51.79.14:5432`, IP por DHCP). En `.env`: `POSTGRES_HOST=10.51.79.14` y `POSTGRES_PORT=5432`. Solo acepta al
  usuario `talent` por SSL desde la PC (`10.51.79.9`) y desde el router de Tailscale (`10.51.79.139`); si cambia la
  IP, editar `/etc/postgresql/17/main/pg_hba.conf` en el CT y `pg_ctlcluster 17 main reload`.
- **Guiones de navegador:** antes de cada corrida, borrar `DispositivoTOTP` y `CodigoRecuperacion` de los usuarios
  demo y `axes_reset`, porque el guion configura la verificación en dos pasos con una clave nueva.
- **Probar las páginas de error reales** (con DEBUG, Django muestra su página técnica, que además lista
  `ADMIN_URL`): `DJANGO_DEBUG=0 uv run python manage.py runserver --insecure`.

**Carga de estudiantes desde Excel:** "Estudiantes" → "Cargar desde Excel" (plantilla, revisar, confirmar).

**Importar una base de la v1** (operador):

```bash
uv run python manage.py importar_v1 ruta/talent_journey.db --colegio "<uuid o nombre>" --anio 2024   # prueba
uv run python manage.py importar_v1 ruta/talent_journey.db --colegio "<uuid o nombre>" --anio 2024 --aplicar
```

**Ciclo de vida** (operador; todos en prueba salvo `--aplicar`):

```bash
uv run python manage.py aplicar_retencion [--colegio "<uuid o nombre>"]
uv run python manage.py rotar_llaves            # tras poner la llave nueva primera en CIFRADO_LLAVES
uv run python manage.py eliminar_colegio "<nombre>" --confirmar "<nombre>" --constancia build/constancia.txt
```

Para eliminar, el colegio debe estar suspendido (panel de plataforma) y haber descargado su exporte completo
("Privacidad").

Para tener una base v1 de prueba: `git worktree add build/v1-flask v1-flask`, correr su `seed.py` (con
`SECRET_KEY` en el entorno y sus dependencias vía `uv run --no-project --with ...`) y copiar
`instance/talent_journey.db`. En la base local de desarrollo el "Colegio Importado (prueba v1)" quedó **eliminado**
(se usó para probar la spec 008); para repetir la importación, crear otro colegio y otra administradora.

**RLS (spec 010):** la base de desarrollo y la de CI usan un rol **sin superusuario**; con un superusuario las
políticas no aplican y `tests/test_rls.py` falla a propósito. Para leer la base cruda en una prueba, usar
`plataforma()`.

**Despliegue:** ver [`deploy/README.md`](../../deploy/README.md).

## Verificar (lo mismo que CI)

```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest
uv run python manage.py makemigrations --check --dry-run
uv run bandit -q -r talent config -c pyproject.toml
uv export --no-dev --no-hashes --format requirements-txt > req.txt && uv run pip-audit -r req.txt --strict
git ls-files | grep -v -E '^(uv\.lock|static/vendor/)' | xargs uv run detect-secrets-hook --baseline .secrets.baseline
```

**Revisar el CI de GitHub por el commit exacto**, no "el último run": justo después del push GitHub todavía no
registra el run nuevo y `gh run list --limit 1` devuelve el anterior (así se reportó en verde un run que había
fallado). Usar `gh run list --commit <sha>`.

**Archivos de texto siempre en UTF-8.** En Windows, redirigir la salida de `python` a un archivo lo escribe en
cp1252. Usar `Path.write_text(..., encoding="utf-8")`; `ruff format --check` en CI falla con
"stream did not contain valid UTF-8".

Para `check --deploy`: `DJANGO_SETTINGS_MODULE=config.settings.prod ALLOWED_HOSTS=x.ejemplo.cl uv run python manage.py check --deploy --fail-level WARNING`.

## Reglas al agregar código

- **Modelo con datos de un colegio:**
  - hereda `ColegioModel` (`talent/colegios/models.py`);
  - su app va en `APPS_DE_COLEGIO` (`tests/rutas_con_id.py`);
  - se obtiene con `obtener_del_colegio_o_404()`.
- **Ruta con `<uuid:pk>`:** se agrega a `RUTAS_CON_ID` con una fábrica que crea el objeto en un colegio. Si no,
  `test_toda_ruta_con_uuid_esta_en_la_matriz` falla.
- **Pruebas con sesión:** usar `entrar(cliente, usuario)` (de `tests/conftest.py`), que deja la sesión verificada si
  la cuenta exige MFA. Para probar el segundo paso: `entrar(cliente, usuario, verificado=False)`.
- **Datos sensibles nuevos:** se guardan con `CampoCifrado` (`talent/core/cifrado.py`).
- **Vistas de colegio:** se protegen con `@requiere_rol(...)`. La lógica va en `services.py`.
- **Auditoría:** las acciones sensibles llaman a `registrar_evento()` (sin datos personales en `detalle`).
- **Pruebas:** el cliente `ClienteSeguro` (`tests/conftest.py`) valida CSRF. Para los POST se usa
  `cliente.enviar(url, datos)`.
- **Nada de estilos ni scripts en línea en las plantillas** (CSP). El JS va en `static/js/app.js`.
- **La tabla de auditoría no acepta `TRUNCATE`.** No usar `TransactionTestCase` ni
  `@pytest.mark.django_db(transaction=True)`, porque su limpieza hace `TRUNCATE`. Las pruebas normales hacen
  rollback y no tienen problema.
- **Frontend vendorizado:** se actualiza según `static/vendor/VERSIONS.md`. `.gitattributes` evita que git cambie
  sus bytes (y sus hashes).

## Capturas y verificación en navegador

Playwright con el Edge instalado, sin agregarlo al proyecto:

```bash
uv run --with playwright python <script>.py build/capturas
```

Se usa `p.chromium.launch(channel="msedge")`. En los selectores, acotar a `main form button[type=submit]`: el
botón "Salir" de la barra también es un `submit`.
