from django.apps import AppConfig


class CuentasConfig(AppConfig):
    name = "talent.cuentas"
    label = "cuentas"
    verbose_name = "Cuentas"

    def ready(self):
        from . import signals  # noqa: F401
