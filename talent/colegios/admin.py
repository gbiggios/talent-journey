from datetime import timedelta

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, OuterRef, Subquery
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path
from django.utils import timezone

from talent.auditoria.admin import RegistraCambiosPlataforma
from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import AnioEscolar, Estudiante, Taller
from talent.cuentas import invitaciones

from .contexto import plataforma
from .contrato import CONTRATO_VERSION
from .middleware import CLAVE_SOPORTE
from .models import AccesoSoporte, Colegio, Membresia


def _conteo(modelo, **filtros):
    """Conteo por colegio para el panel de plataforma: solo números, nunca datos (spec 009, R2)."""
    return Coalesce(
        Subquery(
            modelo.sin_aislamiento.filter(colegio=OuterRef("pk"), **filtros)
            .values("colegio")
            .annotate(n=Count("pk"))
            .values("n")
        ),
        0,
    )


class SoporteForm(forms.Form):
    motivo = forms.CharField(
        label="Motivo (lo verá el colegio)", max_length=300, widget=forms.Textarea(attrs={"rows": 2})
    )
    minutos = forms.IntegerField(
        label="Duración (minutos)", min_value=5, max_value=AccesoSoporte.MAX_MINUTOS, initial=30
    )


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
    list_display = (
        "nombre",
        "estado",
        "plan",
        "uso_estudiantes",
        "uso_talleres",
        "contrato",
        "ultima_actividad",
    )
    list_filter = ("estado", "plan")
    search_fields = ("nombre",)
    inlines = [MembresiaInline]
    change_form_template = "admin/colegios/colegio/change_form.html"
    # Retención, umbral y contrato los decide el colegio (responsable); "eliminado" lo deja solo el comando
    # eliminar_colegio.
    readonly_fields = (
        "retencion_anios",
        "umbral_alerta",
        "contrato_version",
        "contrato_aceptado_en",
        "contrato_aceptado_por",
        "eliminado_en",
    )

    def get_readonly_fields(self, request, obj=None):
        if obj is not None and obj.estado == Colegio.Estado.ELIMINADO:
            return [f.name for f in Colegio._meta.fields]
        return self.readonly_fields

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "estado":
            kwargs["choices"] = [c for c in Colegio.Estado.choices if c[0] != Colegio.Estado.ELIMINADO]
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def changelist_view(self, request, extra_context=None):
        with plataforma():  # los conteos por colegio cruzan colegios (D61)
            respuesta = super().changelist_view(request, extra_context)
            if hasattr(respuesta, "render"):
                respuesta.render()
        return respuesta

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        with plataforma():
            respuesta = super().changeform_view(request, object_id, form_url, extra_context)
            if hasattr(respuesta, "render"):
                respuesta.render()
        return respuesta

    def get_queryset(self, request):
        ultima = Evento.objects.filter(colegio=OuterRef("pk")).order_by("-fecha").values("fecha")[:1]
        return (
            super()
            .get_queryset(request)
            .annotate(
                n_estudiantes=_conteo(Estudiante, activo=True, anonimizado_en__isnull=True),
                n_talleres=_conteo(Taller, activo=True, anio__estado=AnioEscolar.Estado.ACTIVO),
                ultima=Subquery(ultima),
            )
        )

    @admin.display(description="Estudiantes activos")
    def uso_estudiantes(self, obj):
        return f"{obj.n_estudiantes} / {obj.limite_estudiantes}"

    @admin.display(description="Talleres (año activo)")
    def uso_talleres(self, obj):
        return f"{obj.n_talleres} / {obj.limite_talleres}"

    @admin.display(description="Contrato")
    def contrato(self, obj):
        if obj.contrato_version == CONTRATO_VERSION:
            fecha = obj.contrato_aceptado_en
            return f"Aceptado {timezone.localtime(fecha):%d-%m-%Y}" if fecha else "Aceptado"
        return f"Pendiente{' (aceptó ' + obj.contrato_version + ')' if obj.contrato_version else ''}"

    @admin.display(description="Última actividad", ordering="ultima")
    def ultima_actividad(self, obj):
        return f"{timezone.localtime(obj.ultima):%d-%m-%Y %H:%M}" if obj.ultima else "—"

    def get_urls(self):
        propias = [
            path(
                "<uuid:object_id>/invitar/",
                self.admin_site.admin_view(self.invitar_view),
                name="colegios_colegio_invitar",
            ),
            path(
                "<uuid:object_id>/soporte/",
                self.admin_site.admin_view(self.soporte_view),
                name="colegios_colegio_soporte",
            ),
        ]
        return propias + super().get_urls()

    def soporte_view(self, request, object_id):
        """Inicia un acceso de soporte de solo lectura, con motivo y hasta 60 minutos (plan §8; spec 009)."""
        colegio = get_object_or_404(Colegio, pk=object_id)
        if not request.user.is_staff or not request.user.is_superuser:
            raise PermissionDenied
        if colegio.estado != Colegio.Estado.ACTIVO:
            self.message_user(request, "Solo se da soporte a colegios activos.", messages.ERROR)
            return redirect("admin:colegios_colegio_change", colegio.pk)
        form = SoporteForm(request.POST or None)
        if request.method == "POST" and form.is_valid():
            ahora = timezone.now()
            for anterior in AccesoSoporte.objects.filter(operador=request.user, cerrado_en__isnull=True):
                anterior.cerrado_en = ahora
                anterior.save(update_fields=["cerrado_en"])
                registrar_evento(
                    Evento.Accion.SOPORTE_TERMINADO,
                    request=request,
                    colegio=anterior.colegio,
                    recurso=anterior,
                )
            acceso = AccesoSoporte.objects.create(
                colegio=colegio,
                operador=request.user,
                motivo=form.cleaned_data["motivo"],
                inicio=ahora,
                fin=ahora + timedelta(minutes=form.cleaned_data["minutos"]),
            )
            registrar_evento(
                Evento.Accion.SOPORTE_INICIADO,
                request=request,
                colegio=colegio,
                recurso=acceso,
                detalle={"minutos": form.cleaned_data["minutos"]},
            )
            request.session[CLAVE_SOPORTE] = str(acceso.pk)
            return redirect("colegios:panel")
        contexto = {
            **self.admin_site.each_context(request),
            "title": f"Modo soporte en {colegio}",
            "colegio": colegio,
            "form": form,
            "opts": self.model._meta,
        }
        return TemplateResponse(request, "admin/colegios/colegio/soporte.html", contexto)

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
