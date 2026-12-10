"""Carga de estudiantes desde Excel: vistas (spec 007, US1 y US2)."""

from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import path
from django.views.decorators.http import require_POST

from talent.colegios.models import Membresia
from talent.colegios.permisos import requiere_rol
from talent.reportes.exportes import descarga

from .services import carga as servicio

ADMIN = Membresia.Rol.ADMIN_COLEGIO


def _pantalla(request, error=""):
    return render(request, "catalogos/estudiantes/carga.html", {"error": error})


@requiere_rol(ADMIN)
def inicio(request):
    return _pantalla(request)


@requiere_rol(ADMIN)
def plantilla(request):
    return descarga(servicio.plantilla(), "xlsx", "plantilla-estudiantes")


@requiere_rol(ADMIN)
@require_POST
def revisar(request):
    archivo = request.FILES.get("archivo")
    if getattr(request, "subida_excedida", False):
        return _pantalla(request, "El archivo supera los 2 MB.")
    if archivo is None:
        return _pantalla(request, "Elige el archivo de Excel.")
    if not archivo.name.lower().endswith(".xlsx"):
        return _pantalla(request, "Solo se aceptan archivos .xlsx (Libro de Excel).")
    try:
        resultado = servicio.revisar(archivo.read())
    except servicio.ArchivoRechazado as error:
        return _pantalla(request, str(error))
    return render(
        request,
        "catalogos/estudiantes/carga_revisar.html",
        {
            "resultado": resultado,
            "token": servicio.token(request, resultado),
            "aplicables": resultado[servicio.CREAR] + resultado[servicio.ACTUALIZAR],
            "nombre_archivo": archivo.name,
        },
    )


@requiere_rol(ADMIN)
@require_POST
def confirmar(request):
    try:
        resumen = servicio.aplicar(request, request.POST.get("token", ""))
    except servicio.ConfirmacionInvalida as error:
        messages.error(request, str(error))
        return redirect("carga:inicio")
    messages.success(
        request,
        f"Carga lista: {resumen['creados']} creados, {resumen['actualizados']} actualizados, "
        f"{resumen['sin_cambios']} sin cambios y {resumen['omitidos']} omitidos.",
    )
    return redirect("estudiantes:lista")


app_name = "carga"
urlpatterns = [
    path("", inicio, name="inicio"),
    path("plantilla/", plantilla, name="plantilla"),
    path("revisar/", revisar, name="revisar"),
    path("confirmar/", confirmar, name="confirmar"),
]
