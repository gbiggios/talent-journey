"""Producción: HTTPS obligatorio y cookies seguras (plan §6). Despliegue en deploy/ (spec 010)."""

from .base import *  # noqa: F403
from .base import env

DEBUG = False
ALLOWED_HOSTS = [h.strip() for h in env("ALLOWED_HOSTS", obligatorio=True).split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in env("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 31_536_000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_NAME = "__Host-sesion"
CSRF_COOKIE_NAME = "__Host-csrftoken"

# Correo real obligatorio: invitaciones y recuperación de clave dependen de él (spec 002).
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": env("EMAIL_HOST", obligatorio=True),
            "port": int(env("EMAIL_PORT", "587")),
            "username": env("EMAIL_HOST_USER", ""),
            "password": env("EMAIL_HOST_PASSWORD", ""),
            # Solo el SMTP local del ensayo (Mailpit en 127.0.0.1) va sin TLS (spec 010).
            "use_tls": env("EMAIL_USE_TLS", "1") == "1",
        },
    }
}
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "Talent Journey <no-responder@talent.ejemplo.cl>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL

# Errores 500 y alertas de `vigilar` al operador (plan §8; spec 010, R7). Formato: "Nombre <correo>,…".
ADMINS = [a.strip() for a in env("ADMINS", "").split(",") if a.strip()]
LOGGING["handlers"]["correo_operador"] = {  # noqa: F405
    "class": "django.utils.log.AdminEmailHandler",
    "level": "ERROR",
    "filters": ["sin_datos_personales"],
}
LOGGING["loggers"]["django.request"] = {  # noqa: F405
    "handlers": ["consola", "correo_operador"],
    "level": "ERROR",
    "propagate": False,
}
# Un Host inválido es ruido de escáneres: queda en el registro, sin correo (simulacro de la spec 010).
LOGGING["loggers"]["django.security.DisallowedHost"] = {  # noqa: F405
    "handlers": ["consola"],
    "level": "ERROR",
    "propagate": False,
}
EMAIL_SUBJECT_PREFIX = "[Talent Journey] "
