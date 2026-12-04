from .base import *  # noqa: F403

DEBUG = False
ALLOWED_HOSTS = ["testserver"]
# Hash rápido solo en pruebas; producción y desarrollo usan Argon2.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # noqa: S303
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}}
