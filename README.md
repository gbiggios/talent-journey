# Talent Journey

Aplicación web para gestionar los talleres extraprogramáticos (ACLE) de un colegio:
docentes, estudiantes, salas, talleres, clases, asistencia, bitácoras y planificaciones mensuales.

Proyecto de título de **Analista Programador, INACAP (2024)**, desarrollado para un colegio real
y desplegado en su momento en Render + AWS RDS.

## Capturas

| Panel de administración | Informe de asistencia por taller y mes |
|---|---|
| ![Dashboard del administrador](docs/capturas/admin-dashboard.png) | ![Informe general de asistencia](docs/capturas/admin-informe-general.png) |
| **Reporte de asistencia por clase** | **Planificaciones mensuales (admin)** |
| ![Reporte de asistencia](docs/capturas/admin-asistencias.png) | ![Planificaciones del taller](docs/capturas/admin-planificaciones.png) |
| **Docente: asistencia y bitácora de una clase** | **Docente: planificaciones de su taller** |
| ![Detalle de clase del docente](docs/capturas/docente-clase.png) | ![Planificaciones del docente](docs/capturas/docente-planificaciones.png) |

*Datos de demo generados con `seed.py`.*

## Funcionalidades

**Administrador**
- CRUD de docentes (crea su usuario automáticamente), estudiantes, salas y talleres
- Carga masiva de estudiantes desde Excel (`data/plantilla_estudiantes.xlsx`)
- Asignación de estudiantes a talleres
- Programación de clases (individuales o en serie) y suspensión con aviso por correo
- Toma de asistencia, historial y porcentaje mensual por taller
- Revisión de planificaciones mensuales y bitácoras
- Exportes a Excel (asistencia, bitácoras, planificaciones)
- Gestión de perfiles de usuario

**Docente**
- Ve solo sus talleres y clases
- Registra asistencia y bitácora de cada clase
- Crea y edita la planificación mensual de sus talleres

## Stack

Python · Flask 3 · SQLAlchemy · Flask-Login · Flask-WTF (CSRF) · Jinja2 · Bootstrap 4 · jQuery · pandas/openpyxl

Base de datos SQLite en local; cualquier motor compatible con SQLAlchemy vía `SQLALCHEMY_DATABASE_URI`.

## Correr en local

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # y completar SECRET_KEY
python seed.py                    # crea la BD con datos de demo (--reset para recargar)
python run.py                     # http://127.0.0.1:5000
```

Usuarios de demo:

| Rol      | Usuario      | Contraseña |
|----------|--------------|------------|
| Admin    | `admin`      | la que definas en `DEMO_ADMIN_PASSWORD` (`.env`); si la dejas vacía, `seed.py` genera una y la muestra al terminar |
| Docente  | `11111111-1` | su RUT (`11111111-1`) |

Los docentes creados desde el panel usan su RUT como usuario y contraseña inicial.

## Estructura

```
app/
  routes/admin/   panel de administración (un blueprint por módulo)
  routes/user/    panel del docente (+ permisos.py: control de acceso por taller)
  templates/      vistas Jinja
  models.py       modelos SQLAlchemy
config.py         configuración desde .env
seed.py           datos de demo
data/             plantilla Excel para carga de estudiantes
```

## Seguridad

- Contraseñas con hash PBKDF2 (Werkzeug)
- Protección CSRF en formularios y peticiones AJAX
- Control de acceso por rol: todo `/admin` exige administrador en un solo punto (`before_request`)
- Control por propiedad: un docente solo accede a sus talleres, clases y planificaciones
- Secretos fuera del código (`.env`, no versionado)
