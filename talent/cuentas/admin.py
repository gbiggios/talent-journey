from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from talent.auditoria.admin import RegistraCambiosPlataforma
from talent.auditoria.models import Evento

from .models import Usuario


class UsuarioCreationForm(AdminUserCreationForm):
    class Meta:
        model = Usuario
        fields = ("email", "nombre")


class UsuarioChangeForm(UserChangeForm):
    class Meta:
        model = Usuario
        fields = ("email", "nombre", "is_active", "is_staff", "is_superuser")


@admin.register(Usuario)
class UsuarioAdmin(RegistraCambiosPlataforma, UserAdmin):
    accion_auditoria = Evento.Accion.PLATAFORMA_USUARIO_CAMBIADO
    form = UsuarioChangeForm
    add_form = UsuarioCreationForm
    ordering = ("email",)
    list_display = ("email", "nombre", "is_active", "is_superuser")
    list_filter = ("is_active", "is_superuser")
    search_fields = ("email", "nombre")
    fieldsets = (
        (None, {"fields": ("email", "nombre", "password")}),
        ("Estado", {"fields": ("is_active",)}),
        ("Operador de plataforma", {"fields": ("is_staff", "is_superuser")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "nombre", "password1", "password2")}),)
    filter_horizontal = ()

    def has_delete_permission(self, request, obj=None):
        return False  # se desactiva (is_active) en vez de borrar
