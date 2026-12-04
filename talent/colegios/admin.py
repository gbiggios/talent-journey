from django.contrib import admin

from talent.auditoria.admin import RegistraCambiosPlataforma
from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento

from .models import Colegio, Membresia


class MembresiaInline(admin.TabularInline):
    model = Membresia
    extra = 0
    autocomplete_fields = ("usuario",)
    can_delete = False  # se desactiva en vez de borrar


@admin.register(Colegio)
class ColegioAdmin(RegistraCambiosPlataforma, admin.ModelAdmin):
    accion_auditoria = Evento.Accion.PLATAFORMA_COLEGIO_CAMBIADO
    list_display = ("nombre", "estado", "plan", "fecha_alta")
    list_filter = ("estado", "plan")
    search_fields = ("nombre",)
    inlines = [MembresiaInline]

    def colegio_auditado(self, obj):
        return obj

    def has_delete_permission(self, request, obj=None):
        return False  # un colegio se suspende, no se borra (plan §7: fin de contrato en la spec 008)

    def save_formset(self, request, form, formset, change):
        super().save_formset(request, form, formset, change)
        for membresia in formset.new_objects + [obj for obj, _ in formset.changed_objects]:
            registrar_evento(
                Evento.Accion.PLATAFORMA_MEMBRESIA_CAMBIADA,
                request=request,
                colegio=membresia.colegio,
                recurso=membresia,
            )


@admin.register(Membresia)
class MembresiaAdmin(RegistraCambiosPlataforma, admin.ModelAdmin):
    accion_auditoria = Evento.Accion.PLATAFORMA_MEMBRESIA_CAMBIADA
    list_display = ("usuario", "colegio", "rol", "activa")
    list_filter = ("rol", "activa", "colegio")
    autocomplete_fields = ("usuario", "colegio")

    def has_delete_permission(self, request, obj=None):
        return False
