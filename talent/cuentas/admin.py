from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin

from talent.auditoria.admin import RegistraCambiosPlataforma
from talent.auditoria.models import Evento

from . import mfa
from .models import Usuario
from .sesiones import cerrar_sesiones


@admin.register(Usuario)
class UsuarioAdmin(RegistraCambiosPlataforma, UserAdmin):
    """El operador no crea cuentas ni fija claves (FR-005): las cuentas nacen de una invitación."""

    accion_auditoria = Evento.Accion.PLATAFORMA_USUARIO_CAMBIADO
    ordering = ("email",)
    list_display = ("email", "nombre", "is_active", "is_superuser")
    list_filter = ("is_active", "is_superuser")
    search_fields = ("email", "nombre")
    fieldsets = (
        (None, {"fields": ("email", "nombre")}),
        ("Estado", {"fields": ("is_active",)}),
        ("Operador de plataforma", {"fields": ("is_staff", "is_superuser")}),
    )
    filter_horizontal = ()
    actions = ["restablecer_verificacion"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False  # se desactiva (is_active) en vez de borrar

    def get_urls(self):
        # Sin la vista para fijar la contraseña de otra persona.
        return [u for u in super().get_urls() if "password" not in str(u.pattern)]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and "is_active" in form.changed_data and not obj.is_active:
            cerrar_sesiones(obj)  # FR-020: pierde toda sesión de inmediato

    @admin.action(description="Restablecer la verificación en dos pasos (pérdida del teléfono y los códigos)")
    def restablecer_verificacion(self, request, queryset):
        for usuario in queryset:
            mfa.restablecer(request, usuario)
        self.message_user(
            request,
            f"Verificación restablecida para {queryset.count()} cuenta(s): deberán configurarla al entrar.",
            messages.SUCCESS,
        )
