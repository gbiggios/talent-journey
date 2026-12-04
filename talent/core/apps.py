from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "talent.core"
    label = "core"

    def ready(self):
        from django.contrib import admin
        from django.contrib.auth.models import Group

        # El panel de plataforma es solo para el operador (plan §6): ni siquiera is_staff sin superusuario.
        admin.site.has_permission = lambda request: request.user.is_active and request.user.is_superuser
        admin.site.site_header = "Talent Journey · Plataforma"
        admin.site.site_title = "Plataforma"
        admin.site.index_title = "Operación de la plataforma"
        # Los permisos van por membresía y rol de cada colegio, no por grupos de Django.
        if admin.site.is_registered(Group):
            admin.site.unregister(Group)
