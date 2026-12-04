# Stack tecnológico

| Capa | Tecnología | Notas |
|---|---|---|
| Lenguaje | Python 3.13 (venv `.venv`) | Probado con el Python de Anaconda |
| Web | Flask 3 + blueprints | `app/routes/admin/*` (un blueprint por módulo, bajo `/admin`), `app/routes/user/*` (docente, bajo `/docente`), `app/auth.py` |
| ORM | Flask-SQLAlchemy 3 / SQLAlchemy 2 | Modelos en `app/models.py`. Aún **sin migraciones** (se crea con `db.create_all()`) |
| BD | SQLite (`instance/talent_journey.db`) | Cualquier motor de SQLAlchemy vía `SQLALCHEMY_DATABASE_URI`; PyMySQL incluido |
| Sesión | Flask-Login | `login_view = 'auth.login'` |
| Formularios | Flask-WTF + WTForms | CSRF global (`CSRFProtect`); AJAX manda `X-CSRFToken` (configurado en los layouts) |
| Vistas | Jinja2 + Bootstrap 4.5 + jQuery 3.6 + Font Awesome | jQuery y Bootstrap se cargan en el `<head>` de `admin/base_admin.html` y `user/base_user.html` |
| Excel | pandas + openpyxl | Exportes y carga masiva de estudiantes |
| Correo | Flask-Mail | Opcional (aviso de clase suspendida); sin `MAIL_USERNAME` no envía y no falla |
| Caché | Flask-Caching (SimpleCache) | Prácticamente sin uso |
| Config | python-dotenv | `config.py` lee `.env`; `SECRET_KEY` obligatoria |

## Estructura

```
app/
  __init__.py        create_app, registro de blueprints
  models.py          User, DOCENTE, Sala, Taller, Estudiantes, EstudianteTaller, Clase, AsistenciaEstudiante, Planificacion
  routes/admin/      admin.py (before_request: solo admin) + gestion_*.py, historial_asistencia.py, gestionar_planificaciones.py
  routes/user/       docentes*.py, docente_clases.py, permisos.py (taller_del_docente_or_403)
  templates/         admin/, user/, login.html, change_password.html
  utils.py           carga Excel, correo de suspensión
config.py  seed.py  run.py
data/plantilla_estudiantes.xlsx
docs/capturas/       capturas del README
```

## Herramientas de desarrollo

- **Playwright** (solo en `.venv`, no en `requirements.txt`) con el Edge instalado (`channel="msedge"`) para capturas.
- **detect-secrets** (solo en `.venv`) para revisar que no se suban secretos.
