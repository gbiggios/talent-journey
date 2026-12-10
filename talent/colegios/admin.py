from django import forms
from django.contrib import admin, messages
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path

from talent.auditoria.admin import RegistraCambiosPlataforma
from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.cuentas import invitaciones

from .models import Colegio, Membresia


class InvitarAdministradoraForm(forms.Form):
    email = forms.EmailField(label="Correo de la administradora")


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
    change_form_template = "admin/colegios/colegio/change_form.html"
    # La retención la decide el colegio (responsable) y "eliminado" lo deja solo el comando eliminar_colegio.
    readonly_fields = ("retencion_anios", "eliminado_en")

    def get_readonly_fields(self, request, obj=None):
        if obj is not None and obj.estado == Colegio.Estado.ELIMINADO:
            return [f.name for f in Colegio._meta.fields]
        return self.readonly_fields

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "estado":
            kwargs["choices"] = [c for c in Colegio.Estado.choices if c[0] != Colegio.Estado.ELIMINADO]
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def get_urls(self):
        propias = [
            path(
                "<uuid:object_id>/invitar/",
                self.admin_site.admin_view(self.invitar_view),
                name="colegios_colegio_invitar",
            )
        ]
        return propias + super().get_urls()

    def invitar_view(self, request, object_id):
        """El operador invita a la primera administradora del colegio (FR-005); nunca fija su clave."""
        colegio = get_object_or_404(Colegio, pk=object_id)
        form = (
            InvitarAdministradoraForm(request.POST)
            if request.method == "POST"
            else InvitarAdministradoraForm()
        )
        if request.method == "POST" and form.is_valid():
            try:
                invitaciones.invitar(
                    request, form.cleaned_data["email"], Membresia.Rol.ADMIN_COLEGIO, colegio=colegio
                )
            except invitaciones.YaEsMiembro:
                form.add_error("email", "Esa persona ya es parte activa del colegio.")
            else:
                self.message_user(request, "Invitación enviada.", messages.SUCCESS)
                return redirect("admin:colegios_colegio_change", colegio.pk)
        contexto = {
            **self.admin_site.each_context(request),
            "title": f"Invitar administradora a {colegio}",
            "colegio": colegio,
            "form": form,
            "opts": self.model._meta,
        }
        return TemplateResponse(request, "admin/colegios/colegio/invitar.html", contexto)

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
