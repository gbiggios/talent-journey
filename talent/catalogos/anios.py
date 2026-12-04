"""Año escolar: vistas (spec 003, US1)."""

from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import path
from django.views.decorators.http import require_POST

from talent.colegios.models import Membresia
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol

from .models import AnioEscolar
from .services import anios as servicio
from .services.talleres import Rechazo, copiar_talleres

ADMIN = Membresia.Rol.ADMIN_COLEGIO


class AnioForm(forms.Form):
    anio = forms.IntegerField(label="Año", min_value=2000, max_value=2100)
    inicio = forms.DateField(label="Inicio de clases", widget=forms.DateInput(attrs={"type": "date"}))
    termino = forms.DateField(label="Término de clases", widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        datos = super().clean()
        if datos.get("inicio") and datos.get("termino") and datos["inicio"] >= datos["termino"]:
            self.add_error("termino", "El término debe ser posterior al inicio.")
        return datos


@requiere_rol(ADMIN)
def lista(request, form=None):
    return render(
        request,
        "catalogos/anios/lista.html",
        {"anios": AnioEscolar.objects.all(), "form": form or AnioForm()},
    )


@requiere_rol(ADMIN)
@require_POST
def nuevo(request):
    form = AnioForm(request.POST)
    if form.is_valid():
        try:
            anio = servicio.crear_anio(request, **form.cleaned_data)
        except servicio.AnioDuplicado:
            form.add_error("anio", "Ese año ya existe en tu colegio.")
        else:
            messages.success(request, f"Año {anio} creado en preparación: ya puedes armar sus talleres.")
            return redirect("anios:lista")
    return lista(request, form=form)


@requiere_rol(ADMIN)
@require_POST
def activar(request, pk):
    anio = obtener_del_colegio_o_404(request, AnioEscolar, pk)
    try:
        servicio.activar(request, anio)
    except servicio.AnioCerrado as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request, f"El año {anio} está activo. El año anterior quedó cerrado (solo consulta)."
        )
    return redirect("anios:lista")


@requiere_rol(ADMIN)
@require_POST
def copiar(request, pk):
    destino = obtener_del_colegio_o_404(request, AnioEscolar, pk)
    origen = servicio.anio_origen_para_copiar(destino)
    if origen is None:
        messages.error(request, "No hay otro año desde el cual copiar talleres.")
        return redirect("anios:lista")
    try:
        resumen = copiar_talleres(request, origen, destino)
    except Rechazo as error:
        messages.error(request, str(error))
    else:
        texto = f"Se copiaron {len(resumen['copiados'])} talleres de {origen} a {destino}."
        if resumen["omitidos"]:
            texto += f" Omitidos (ya existían o sin sala/docente activos): {', '.join(resumen['omitidos'])}."
        if resumen["bloques_omitidos"]:
            texto += f" {resumen['bloques_omitidos']} bloques de horario no se copiaron por choques."
        messages.success(request, texto)
    return redirect("anios:lista")


app_name = "anios"
urlpatterns = [
    path("", lista, name="lista"),
    path("nuevo/", nuevo, name="nuevo"),
    path("<uuid:pk>/activar/", activar, name="activar"),
    path("<uuid:pk>/copiar/", copiar, name="copiar"),
]
