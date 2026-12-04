from .base import *  # noqa: F403
from .base import env

# DJANGO_DEBUG=0 permite probar en local las páginas de error reales
# (con `runserver --insecure` para servir los estáticos).
# Ojo: la página de depuración de Django lista todas las rutas, incluida ADMIN_URL.
# Nunca DEBUG en producción (lo vigila `check --deploy` en CI).
DEBUG = env("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
