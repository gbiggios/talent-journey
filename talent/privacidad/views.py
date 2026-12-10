"""Privacidad: derechos de los titulares, retención y exporte completo (spec 008)."""

from django import forms
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_http_methods, require_POST

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import Estudiante
from talent.catalogos.services.talleres import Rechazo
from talent.colegios.models import Membresia
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol
from talent.reportes.exportes import descarga, nombre_archivo

from .services import exporte as servicio_exporte
from .services import retencion as servicio_retencion
from .services import titulares

ADMIN = Membresia.Rol.ADMIN_COLEGIO
CONFIRMACION = "ANONIMIZAR"


class RetencionForm(forms.Form):
    retencion_anios = forms.IntegerField(
        label="Años que se guardan los datos de un año escolar cerrado",
        min_value=1,
        max_value=10,
        error_messages={"min_value": "Mínimo 1 año.", "max_value": "Máximo 10 años."},
    )


# --- Configuración y exporte completo ---------------------------------------------------------------------


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def inicio(request):
    colegio = request.colegio
    form = RetencionForm(request.POST or None, initial={"retencion_anios": colegio.retencion_anios})
    if request.method == "POST" and form.is_valid():
        if servicio_retencion.cambiar(request, colegio, form.cleaned_data["retencion_anios"]):
            messages.success(request, f"Retención actualizada a {colegio.retencion_anios} años.")
        return redirect("privacidad:inicio")
    return render(
        request,
        "privacidad/privacidad.html",
        {"form": form, "previa": servicio_retencion.vista_previa(colegio), "ahora": timezone.localdate()},
    )


@requiere_rol(ADMIN)
@require_POST
def exporte(request):
    if not request.user.check_password(request.POST.get("clave", "")):
        registrar_evento(Evento.Accion.EXPORTE_COMPLETO, request=request, resultado=Evento.Resultado.DENEGADO)
        messages.error(request, "La contraseña no es correcta: no se generó el exporte.")
        return redirect("privacidad:inicio")
    contenido, registros = servicio_exporte.exporte_completo(request.colegio, request.user)
    registrar_evento(Evento.Accion.EXPORTE_COMPLETO, request=request, detalle={"registros": registros})
    respuesta = HttpResponse(contenido, content_type="application/zip")
    nombre = nombre_archivo("datos", request.colegio.nombre, timezone.localdate())
    respuesta["Content-Disposition"] = content_disposition_header(True, f"{nombre}.zip")
    respuesta["Cache-Control"] = "no-store"
    return respuesta


# --- Un estudiante ----------------------------------------------------------------------------------------


@requiere_rol(ADMIN)
def datos(request, pk):
    estudiante = obtener_del_colegio_o_404(request, Estudiante, pk)
    formato = "json" if request.GET.get("formato") == "json" else "xlsx"
    try:
        contenido, tipo = titulares.exportar(request, estudiante, formato)
    except Rechazo as error:
        messages.error(request, str(error))
        return redirect("estudiantes:detalle", pk=estudiante.pk)
    nombre = nombre_archivo("datos estudiante", timezone.localdate())
    if formato == "json":
        respuesta = HttpResponse(contenido, content_type=tipo)
        respuesta["Content-Disposition"] = content_disposition_header(True, f"{nombre}.json")
        respuesta["Cache-Control"] = "no-store"
        return respuesta
    return descarga(contenido, "xlsx", nombre)


def _accion(request, pk, hacer, exito, sin_efecto):
    estudiante = obtener_del_colegio_o_404(request, Estudiante, pk)
    try:
        hizo = hacer(estudiante)
    except Rechazo as error:
        messages.error(request, str(error))
    else:
        (messages.success if hizo else messages.info)(request, exito if hizo else sin_efecto)
    return redirect(reverse("estudiantes:detalle", kwargs={"pk": estudiante.pk}) + "#derechos")


@requiere_rol(ADMIN)
@require_POST
def bloquear(request, pk):
    motivo = request.POST.get("motivo", "")
    if motivo not in Estudiante.MotivoBloqueo.values:
        motivo = Estudiante.MotivoBloqueo.OTRO
    return _accion(
        request,
        pk,
        lambda e: titulares.bloquear(request, e, motivo),
        "Datos bloqueados: no se tratarán hasta que los desbloquees.",
        "Ya estaba bloqueado.",
    )


@requiere_rol(ADMIN)
@require_POST
def desbloquear(request, pk):
    return _accion(
        request,
        pk,
        lambda e: titulares.desbloquear(request, e),
        "Datos desbloqueados.",
        "No estaba bloqueado.",
    )


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def anonimizar(request, pk):
    estudiante = obtener_del_colegio_o_404(request, Estudiante, pk)
    if estudiante.anonimizado:
        messages.info(request, "Este estudiante ya fue anonimizado.")
        return redirect("estudiantes:detalle", pk=estudiante.pk)
    error = ""
    if request.method == "POST":
        if request.POST.get("confirmacion", "").strip() == CONFIRMACION:
            conteos = titulares.anonimizar(request, estudiante)
            messages.success(
                request,
                f"Estudiante anonimizado: {conteos['inscripciones_dadas_de_baja']} inscripciones dadas de "
                f"baja y {conteos['notas_borradas']} notas borradas.",
            )
            return redirect("estudiantes:detalle", pk=estudiante.pk)
        error = f"Escribe {CONFIRMACION} para confirmar. No se cambió nada."
    return render(
        request,
        "privacidad/anonimizar.html",
        {
            "estudiante": estudiante,
            "menciones": titulares.menciones(estudiante),
            "confirmacion": CONFIRMACION,
            "error": error,
        },
    )


app_name = "privacidad"
urlpatterns = [
    path("", inicio, name="inicio"),
    path("exporte/", exporte, name="exporte"),
    path("estudiante/<uuid:pk>/datos/", datos, name="datos"),
    path("estudiante/<uuid:pk>/bloquear/", bloquear, name="bloquear"),
    path("estudiante/<uuid:pk>/desbloquear/", desbloquear, name="desbloquear"),
    path("estudiante/<uuid:pk>/anonimizar/", anonimizar, name="anonimizar"),
]
