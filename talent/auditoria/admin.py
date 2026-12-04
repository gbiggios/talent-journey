from django.contrib import admin

from .models import Evento
from .services import registrar_evento


class RegistraCambiosPlataforma:
    """Mixin para ModelAdmin: registra en la auditoría cada alta/cambio hecho por el operador (FR-017)."""

    accion_auditoria = None

    def colegio_auditado(self, obj):
        return getattr(obj, "colegio", None)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        registrar_evento(
            self.accion_auditoria,
            request=request,
            colegio=self.colegio_auditado(obj),
            recurso=obj,
            detalle={"operacion": "cambio" if change else "alta", "campos": sorted(form.changed_data)},
        )


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    """Auditoría en solo lectura: nadie, ni el operador, la edita o borra (FR-019)."""

    list_display = ("fecha", "accion", "resultado", "actor", "colegio", "recurso_tipo", "recurso_id", "ip")
    list_filter = ("accion", "resultado", "colegio")
    search_fields = ("recurso_id",)
    date_hierarchy = "fecha"
    readonly_fields = [f.name for f in Evento._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
