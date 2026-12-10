"""Configuración común a todos los entornos.

Todo valor sensible sale de variables de entorno (memoria/plan-seguridad.md §6, D03).
En desarrollo se leen desde `.env`; en producción las entrega el orquestador.
"""

import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.utils.csp import CSP
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def env(nombre, defecto=None, obligatorio=False):
    """Lee una variable de entorno; una variable vacía cuenta como no definida."""
    valor = os.environ.get(nombre) or defecto
    if obligatorio and not valor:
        raise ImproperlyConfigured(f"Falta la variable de entorno {nombre} (ver .env.example).")
    return valor


SECRET_KEY = env("DJANGO_SECRET_KEY", obligatorio=True)
DEBUG = False
ALLOWED_HOSTS = []

# Ruta del panel de plataforma: no predecible (plan §6).
ADMIN_URL = env("ADMIN_URL", obligatorio=True).strip("/")
# Llave del HMAC con que la auditoría registra identificadores sin guardarlos en claro (plan §8).
AUDITORIA_HMAC_KEY = env("AUDITORIA_HMAC_KEY", obligatorio=True)
# Llaves de cifrado de campos (plan §7), separadas por coma: la primera cifra, todas descifran (rotación).
CIFRADO_LLAVES = [k.strip() for k in env("CIFRADO_LLAVES", obligatorio=True).split(",") if k.strip()]
# Llave del índice ciego (HMAC) para buscar y exigir unicidad del RUT sin descifrarlo (spec 003, R1).
# Distinta de las demás; cambiarla obliga a recalcular los índices.
INDICE_CIEGO_LLAVE = env("INDICE_CIEGO_LLAVE", obligatorio=True)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_htmx",
    "axes",
    "talent.core",
    "talent.cuentas",
    "talent.colegios",
    "talent.auditoria",
    "talent.catalogos",
    "talent.clases",
    "talent.importacion",
    "talent.privacidad",
]

# Subidas (plan §6, spec 007 R3): todo archivo queda en memoria y nunca en disco; sobre el límite se descarta.
FILE_UPLOAD_HANDLERS = ["talent.core.subidas.SubidaEnMemoria"]
SUBIDA_MAX_BYTES = 2 * 1024 * 1024

# Proxies cuya cabecera X-Real-IP se acepta (spec 010, R4). Vacío fuera del servidor.
PROXIES_CONFIABLES = [p.strip() for p in env("PROXIES_CONFIABLES", "").split(",") if p.strip()]
# django-axes cuenta intentos por REMOTE_ADDR, que IPRealMiddleware ya dejó con la IP real.
AXES_IPWARE_META_PRECEDENCE_ORDER = ("REMOTE_ADDR",)

MIDDLEWARE = [
    "talent.core.middleware.IPRealMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "talent.core.middleware.PermissionsPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    # Después de MessageMiddleware: al vencer la sesión se deja un mensaje para el login.
    "talent.cuentas.middleware.VersionSesionMiddleware",
    "talent.cuentas.middleware.ExpiracionSesionMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
    "talent.cuentas.middleware.SegundoPasoMiddleware",
    "talent.colegios.middleware.ColegioActivoMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.csp",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "talent.colegios.context_processors.colegio_activo",
                "talent.cuentas.context_processors.segundo_paso",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "talent"),
        "USER": env("POSTGRES_USER", "talent"),
        "PASSWORD": env("POSTGRES_PASSWORD", obligatorio=True),
        "HOST": env("POSTGRES_HOST", "127.0.0.1"),
        "PORT": env("POSTGRES_PORT", "5433"),
        "CONN_MAX_AGE": 60,
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Cuentas (plan §5) ---
AUTH_USER_MODEL = "cuentas.Usuario"
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "cuentas:entrar"
LOGIN_REDIRECT_URL = "colegios:panel"
LOGOUT_REDIRECT_URL = "cuentas:entrar"
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",  # bloqueo por intentos (plan §5), siempre primero
    "django.contrib.auth.backends.ModelBackend",
]
PASSWORD_RESET_TIMEOUT = 60 * 60  # enlace de recuperación: 1 hora (FR-015)
INVITACION_VIGENCIA = timedelta(hours=72)  # FR-002
INACTIVIDAD_ADMIN = 30 * 60  # FR-021: administradores y operador
INACTIVIDAD_DOCENTE = 8 * 60 * 60

# Verificación en dos pasos (FR-007–FR-011)
MFA_EMISOR = "Talent Journey"
MFA_MAX_FALLOS = 5
MFA_BLOQUEO = timedelta(minutes=15)
MFA_CODIGOS_RECUPERACION = 10

# Bloqueo por intentos (django-axes, research R4)
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_RESET_ON_SUCCESS = True
AXES_USERNAME_FORM_FIELD = "username"
AXES_USERNAME_CALLABLE = "talent.cuentas.axes.correo_normalizado"
AXES_LOCKOUT_CALLABLE = "talent.cuentas.axes.respuesta_bloqueo"
AXES_DISABLE_ACCESS_LOG = True
AXES_VERBOSE = False

# --- Correo (research R8): consola en desarrollo; SMTP en producción (spec 010) ---
# Django 6.1 reemplaza los settings EMAIL_* por MAILERS; las variables de entorno conservan su nombre.
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "Talent Journey <no-responder@ejemplo.cl>")
_CORREO_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
MAILERS = {"default": {"BACKEND": _CORREO_BACKEND}}
if _CORREO_BACKEND.endswith("smtp.EmailBackend"):
    MAILERS["default"]["OPTIONS"] = {
        "host": env("EMAIL_HOST", obligatorio=True),
        "port": int(env("EMAIL_PORT", "587")),
        "username": env("EMAIL_HOST_USER", ""),
        "password": env("EMAIL_HOST_PASSWORD", ""),
        "use_tls": True,
    }

# --- Sesiones y cookies (plan §5) ---
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 8 * 60 * 60
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_FAILURE_VIEW = "talent.core.views.csrf_fallido"

# --- Cabeceras de seguridad (plan §6) ---
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
SECURE_CSP = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.NONCE],
    "style-src": [CSP.SELF],
    "img-src": [CSP.SELF, "data:"],
    "font-src": [CSP.SELF],
    "connect-src": [CSP.SELF],
    "object-src": [CSP.NONE],
    "base-uri": [CSP.NONE],
    "form-action": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
}
PERMISSIONS_POLICY = "camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()"

# --- Idioma y zona horaria ---
LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True

# --- Archivos estáticos (servidos desde el propio dominio) ---
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# --- Logging: a stdout, sin datos personales (plan §7) ---
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"sin_datos_personales": {"()": "talent.core.logging.FiltroDatosPersonales"}},
    "formatters": {"simple": {"format": "{asctime} {levelname} {name} {message}", "style": "{"}},
    "handlers": {
        "consola": {
            "class": "logging.StreamHandler",
            "formatter": "simple",
            "filters": ["sin_datos_personales"],
        }
    },
    "root": {"handlers": ["consola"], "level": env("LOG_LEVEL", "INFO")},
    "loggers": {"django.db.backends": {"level": "WARNING"}, "axes": {"level": "WARNING"}},
}
