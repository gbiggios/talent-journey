"""Lo del colegio como cliente: contrato, configuración, actividad y fin del soporte (spec 009)."""

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.services import limites
from talent.catalogos.services.anios import anio_activo

from .contrato import CONTRATO_VERSION, aceptado, aceptar
from .middleware import CLAVE_SOPORTE
from .models import AccesoSoporte, Membresia
from .permisos import requiere_rol

ADMIN = Membresia.Rol.ADMIN_COLEGIO
POR_PAGINA = 50
# Grupos de la página de actividad: prefijos de la acción de auditoría.
GRUPOS = {
    "sesiones": (
        "Sesiones y cuentas",
        ("sesion_", "mfa_", "clave_", "codigo", "codigos_", "cuenta_", "colegio_"),
    ),
    "personas": ("Personas", ("invitacion_", "membresia_")),
    "estudiantes": ("Estudiantes", ("estudiante", "inscripcion_", "datos_titular")),
    "talleres": ("Talleres y calendario", ("taller", "horario_", "sala_", "anio_", "periodo_", "clase")),
    "asistencia": ("Asistencia y registros", ("asistencia_", "bitacora_", "planificacion_")),
    "exportes": ("Exportes", ("exporte_",)),
    "soporte": ("Soporte", ("soporte_",)),
    "privacidad": ("Contrato y privacidad", ("contrato_", "retencion_", "configuracion_", "importacion_")),
    "accesos": ("Accesos denegados", ("acceso_",)),
}


@requiere_rol()
@require_http_methods(["GET", "POST"])
def contrato(request):
    colegio = request.colegio
    puede_aceptar = request.membresia.rol == ADMIN and not request.soporte
    error = ""
    if request.method == "POST":
        if not puede_aceptar:
            raise PermissionDenied
        if request.POST.get("acepto") == "on":
            aceptar(request, colegio)
            messages.success(request, "Contrato aceptado. Ya puedes usar la plataforma.")
            return redirect("colegios:panel")
        error = "Marca la casilla para aceptar el contrato."
    return render(
        request,
        "colegios/contrato.html",
        {
            "vigente": aceptado(colegio),
            "puede_aceptar": puede_aceptar,
            "version": CONTRATO_VERSION,
            "error": error,
        },
    )


class ConfiguracionForm(forms.Form):
    umbral_alerta = forms.IntegerField(
        label="Umbral de alerta de baja asistencia (%)",
        min_value=1,
        max_value=100,
        error_messages={"min_value": "Mínimo 1 %%.", "max_value": "Máximo 100 %%."},
    )


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def configuracion(request):
    colegio = request.colegio
    form = ConfiguracionForm(request.POST or None, initial={"umbral_alerta": colegio.umbral_alerta})
    if request.method == "POST" and form.is_valid():
        antes, despues = colegio.umbral_alerta, form.cleaned_data["umbral_alerta"]
        if antes != despues:
            colegio.umbral_alerta = despues
            colegio.save(update_fields=["umbral_alerta"])
            registrar_evento(
                Evento.Accion.CONFIGURACION_CAMBIADA,
                request=request,
                detalle={"campo": "umbral_alerta", "antes": antes, "despues": despues},
            )
            messages.success(request, f"Umbral de alerta actualizado a {despues} %.")
        return redirect("colegios:configuracion")
    return render(
        request,
        "colegios/configuracion.html",
        {"form": form, "uso": limites.uso(anio_activo()), "anio": anio_activo(), "version": CONTRATO_VERSION},
    )


@requiere_rol(ADMIN)
def actividad(request):
    grupo = request.GET.get("grupo", "")
    eventos = Evento.objects.filter(colegio=request.colegio).select_related("actor")
    if grupo in GRUPOS:
        filtro = Q()
        for prefijo in GRUPOS[grupo][1]:
            filtro |= Q(accion__startswith=prefijo)
        eventos = eventos.filter(filtro)
    return render(
        request,
        "colegios/actividad.html",
        {
            "pagina": Paginator(eventos, POR_PAGINA).get_page(request.GET.get("page")),
            "grupos": [(clave, nombre) for clave, (nombre, _) in GRUPOS.items()],
            "grupo": grupo,
            "soportes": AccesoSoporte.objects.filter(colegio=request.colegio).select_related("operador")[:20],
        },
    )


@require_POST
def terminar_soporte(request):
    acceso = getattr(request, "soporte", None)
    if acceso is not None:
        acceso.cerrado_en = timezone.now()
        acceso.save(update_fields=["cerrado_en"])
        registrar_evento(Evento.Accion.SOPORTE_TERMINADO, request=request, recurso=acceso)
    request.session.pop(CLAVE_SOPORTE, None)
    return redirect("admin:index")
