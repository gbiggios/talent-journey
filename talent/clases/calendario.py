"""Calendario del año: períodos sin clases y generar las clases de todos los talleres (spec 004, US1)."""

from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import path
from django.utils import timezone
from django.views.decorators.http import require_POST

from talent.catalogos.models import AnioEscolar
from talent.catalogos.services.anios import AnioCerrado
from talent.catalogos.services.talleres import Rechazo
from talent.colegios.models import Membresia
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol

from .models import PeriodoSinClases
from .services import calendario as servicio
from .services.clases import generar_anio

ADMIN = Membresia.Rol.ADMIN_COLEGIO
FECHA = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class RangoForm(forms.Form):
    desde = forms.DateField(widget=FECHA, error_messages={"required": "Indica la fecha de inicio."})
    hasta = forms.DateField(widget=FECHA, error_messages={"required": "Indica la fecha de término."})

    @classmethod
    def para(cls, anio, prefix=None):
        """Por defecto, desde hoy (o el inicio del año) hasta el término del año."""
        desde = min(max(timezone.localdate(), anio.inicio), anio.termino)
        return cls(initial={"desde": desde, "hasta": anio.termino}, prefix=prefix)


class PeriodoForm(RangoForm):
    descripcion = forms.CharField(
        label="Descripción",
        max_length=80,
        help_text="Por ejemplo «Vacaciones de invierno» o «Feriado 21 de mayo».",
        error_messages={"required": "Escribe una descripción."},
    )


def resumen_generacion(resumen):
    texto = f"Se crearon {resumen['creadas']} clases"
    if "talleres" in resumen:
        texto += f" en {resumen['talleres']} talleres"
    texto += "."
    if resumen["existentes"]:
        texto += f" {resumen['existentes']} ya existían."
    if resumen["sin_clases"]:
        texto += f" {resumen['sin_clases']} caían en períodos sin clases."
    if resumen.get("sin_horario"):
        texto += f" {resumen['sin_horario']} talleres no tienen horario."
    return texto


@requiere_rol(ADMIN)
def lista(request, pk, periodo_form=None, generar_form=None):
    anio = obtener_del_colegio_o_404(request, AnioEscolar, pk)
    return render(
        request,
        "clases/calendario/lista.html",
        {
            "anio": anio,
            "periodos": anio.periodos_sin_clases.all(),
            "periodo_form": periodo_form or PeriodoForm(),
            "generar_form": generar_form or RangoForm.para(anio, prefix="generar"),
        },
    )


@requiere_rol(ADMIN)
@require_POST
def nuevo(request, pk):
    anio = obtener_del_colegio_o_404(request, AnioEscolar, pk)
    form = PeriodoForm(request.POST)
    if form.is_valid():
        try:
            periodo, suspendidas = servicio.crear_periodo(request, anio, **form.cleaned_data)
        except (Rechazo, AnioCerrado) as error:
            form.add_error(None, str(error))
        else:
            texto = f"«{periodo}» registrado."
            if suspendidas:
                texto += f" Se suspendieron {suspendidas} clases que caían en esas fechas."
            messages.success(request, texto)
            return redirect("calendario:lista", pk=anio.pk)
    return lista(request, pk, periodo_form=form)


@requiere_rol(ADMIN)
@require_POST
def quitar(request, pk):
    periodo = obtener_del_colegio_o_404(request, PeriodoSinClases, pk)
    try:
        anio = servicio.quitar_periodo(request, periodo)
    except AnioCerrado as error:
        messages.error(request, str(error))
        return redirect("calendario:lista", pk=periodo.anio_id)
    messages.success(request, "Período quitado. Las clases que suspendió siguen suspendidas.")
    return redirect("calendario:lista", pk=anio.pk)


@requiere_rol(ADMIN)
@require_POST
def generar(request, pk):
    anio = obtener_del_colegio_o_404(request, AnioEscolar, pk)
    form = RangoForm(request.POST, prefix="generar")
    if form.is_valid():
        try:
            resumen = generar_anio(request, anio, **form.cleaned_data)
        except (Rechazo, AnioCerrado) as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, resumen_generacion(resumen))
            return redirect("calendario:lista", pk=anio.pk)
    return lista(request, pk, generar_form=form)


app_name = "calendario"
urlpatterns = [
    path("<uuid:pk>/", lista, name="lista"),
    path("<uuid:pk>/nuevo/", nuevo, name="nuevo"),
    path("periodos/<uuid:pk>/quitar/", quitar, name="quitar"),
    path("<uuid:pk>/generar/", generar, name="generar"),
]
