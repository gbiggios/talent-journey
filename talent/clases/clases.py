"""Clases de un taller, asistencia, bitácora y resumen (spec 004 y spec 005 US3)."""

from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import path
from django.views.decorators.http import require_http_methods, require_POST

from talent.catalogos.models import Taller
from talent.catalogos.services.anios import AnioCerrado
from talent.catalogos.services.talleres import Rechazo
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol

from .acceso import ADMIN, admin_o_responsable, es_admin
from .calendario import FECHA, RangoForm, resumen_generacion
from .models import LARGO_TEXTO, Asistencia, Bitacora, Clase
from .services import asistencia as servicio_asistencia
from .services import bitacora as servicio_bitacora
from .services import clases as servicio

HORA = forms.TimeInput(attrs={"type": "time"}, format="%H:%M")


class ClaseForm(forms.Form):
    fecha = forms.DateField(widget=FECHA, error_messages={"required": "Indica la fecha."})
    inicio = forms.TimeField(widget=HORA, error_messages={"required": "Indica la hora de inicio."})
    fin = forms.TimeField(
        label="Término", widget=HORA, error_messages={"required": "Indica la hora de término."}
    )


class SuspenderForm(forms.Form):
    motivo = forms.ChoiceField(choices=Clase.Motivo.choices)


# --- Clases de un taller ----------------------------------------------------------------------------------


@requiere_rol(ADMIN)
def taller(request, pk, clase_form=None, generar_form=None):
    taller = obtener_del_colegio_o_404(request, Taller, pk)
    return render(
        request,
        "clases/clases/taller.html",
        {
            "taller": taller,
            "clases": servicio.con_estado(taller.clases.all()),
            "editable": not taller.anio.cerrado,
            "clase_form": clase_form or ClaseForm(),
            "generar_form": generar_form or RangoForm.para(taller.anio, prefix="generar"),
        },
    )


@requiere_rol(ADMIN)
@require_POST
def generar(request, pk):
    taller_ = obtener_del_colegio_o_404(request, Taller, pk)
    form = RangoForm(request.POST, prefix="generar")
    if form.is_valid():
        try:
            resumen = servicio.generar_taller(request, taller_, **form.cleaned_data)
        except (Rechazo, AnioCerrado) as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, resumen_generacion(resumen))
            return redirect("clases:taller", pk=taller_.pk)
    return taller(request, pk, generar_form=form)


@requiere_rol(ADMIN)
@require_POST
def nueva(request, pk):
    taller_ = obtener_del_colegio_o_404(request, Taller, pk)
    form = ClaseForm(request.POST)
    if form.is_valid():
        try:
            clase = servicio.crear_clase(request, taller_, **form.cleaned_data)
        except (Rechazo, AnioCerrado) as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Clase del {clase.fecha:%d-%m-%Y} creada.")
            return redirect("clases:taller", pk=taller_.pk)
    return taller(request, pk, clase_form=form)


@requiere_rol()
def resumen(request, pk):
    taller_ = obtener_del_colegio_o_404(request, Taller, pk)
    admin_o_responsable(request, taller_)
    return render(
        request,
        "clases/clases/resumen.html",
        {
            "taller": taller_,
            "es_admin": es_admin(request),
            **servicio_asistencia.resumen_taller(taller_),
        },
    )


# --- Una clase --------------------------------------------------------------------------------------------


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def editar(request, pk):
    clase = obtener_del_colegio_o_404(request, Clase, pk)
    if request.method == "POST":
        form = ClaseForm(request.POST)
        if form.is_valid():
            try:
                servicio.editar_clase(request, clase, **form.cleaned_data)
            except (Rechazo, AnioCerrado) as error:
                form.add_error(None, str(error))
            else:
                messages.success(request, "Clase actualizada.")
                return redirect("clases:taller", pk=clase.taller_id)
    else:
        form = ClaseForm(initial={"fecha": clase.fecha, "inicio": clase.inicio, "fin": clase.fin})
    (clase,) = servicio.con_estado(Clase.objects.filter(pk=clase.pk).select_related("taller__anio"))
    return render(
        request,
        "clases/clases/editar.html",
        {
            "clase": clase,
            "form": form,
            "suspender_form": SuspenderForm(),
            "editable": not clase.taller.anio.cerrado and clase.estado_clave != "registrada",
            "cerrado": clase.taller.anio.cerrado,
        },
    )


def _accion(request, pk, hacer, exito, sin_efecto):
    clase = obtener_del_colegio_o_404(request, Clase, pk)
    try:
        hizo = hacer(clase)
    except (Rechazo, AnioCerrado) as error:
        messages.error(request, str(error))
    else:
        if hizo:
            messages.success(request, exito)
        else:
            messages.info(request, sin_efecto)
    return clase


@requiere_rol(ADMIN)
@require_POST
def suspender(request, pk):
    form = SuspenderForm(request.POST)
    motivo = form.cleaned_data["motivo"] if form.is_valid() else Clase.Motivo.OTRO
    clase = _accion(
        request,
        pk,
        lambda c: servicio.suspender(request, c, motivo),
        "Clase suspendida.",
        "La clase ya estaba suspendida.",
    )
    return redirect("clases:editar", pk=clase.pk)


@requiere_rol(ADMIN)
@require_POST
def reactivar(request, pk):
    clase = _accion(
        request,
        pk,
        lambda c: servicio.reactivar(request, c),
        "Clase reactivada.",
        "La clase no estaba suspendida.",
    )
    return redirect("clases:editar", pk=clase.pk)


@requiere_rol(ADMIN)
@require_POST
def eliminar(request, pk):
    clase = obtener_del_colegio_o_404(request, Clase, pk)
    try:
        taller_ = servicio.eliminar(request, clase)
    except (Rechazo, AnioCerrado) as error:
        messages.error(request, str(error))
        return redirect("clases:editar", pk=clase.pk)
    messages.success(request, "Clase eliminada.")
    return redirect("clases:taller", pk=taller_.pk)


# --- Asistencia -------------------------------------------------------------------------------------------


@requiere_rol()
@require_http_methods(["GET", "POST"])
def asistencia(request, pk):
    clase = obtener_del_colegio_o_404(request, Clase, pk)
    admin_o_responsable(request, clase.taller)
    estudiantes = list(servicio_asistencia.nomina(clase))
    if request.method == "POST":
        marcas = {}
        for estudiante in estudiantes:  # solo la nómina calculada aquí: lo demás del POST se ignora
            eid = str(estudiante.pk)
            estado = request.POST.get(f"estado_{eid}")
            if estado in ("presente", "ausente"):
                marcas[eid] = {
                    "presente": estado == "presente",
                    "motivo": request.POST.get(f"motivo_{eid}", ""),
                    "nota": request.POST.get(f"nota_{eid}", ""),
                }
        try:
            resultado = servicio_asistencia.guardar(request, clase, marcas)
        except (Rechazo, AnioCerrado) as error:
            messages.error(request, str(error))
        else:
            if resultado["registrados"]:
                messages.success(request, f"Asistencia registrada ({resultado['registrados']} estudiantes).")
            elif resultado["cambios"]:
                messages.success(request, f"Asistencia corregida ({resultado['cambios']} cambios).")
            else:
                messages.info(request, "No había cambios que guardar.")
            return redirect("clases:asistencia", pk=clase.pk)
    return _pantalla_clase(request, clase, estudiantes)


def _pantalla_clase(request, clase, estudiantes=None, texto_bitacora=None):
    """Asistencia y bitácora de la clase en una sola pantalla."""
    estudiantes = list(servicio_asistencia.nomina(clase)) if estudiantes is None else estudiantes
    registros = {a.estudiante_id: a for a in clase.asistencias.all()}
    filas = [(e, registros.get(e.pk)) for e in estudiantes]
    try:
        servicio_asistencia.validar_registrable(clase)
        bloqueo = ""
    except (Rechazo, AnioCerrado) as error:
        bloqueo = str(error)
    if texto_bitacora is None:
        bitacora = Bitacora.objects.filter(clase=clase).first()
        texto_bitacora = bitacora.texto if bitacora else ""
    return render(
        request,
        "clases/clases/asistencia.html",
        {
            "clase": clase,
            "filas": filas,
            "bloqueo": bloqueo,
            "motivos": Asistencia.Motivo.choices,
            "largo_nota": servicio_asistencia.LARGO_NOTA,
            "largo_bitacora": LARGO_TEXTO,
            "texto_bitacora": texto_bitacora,
            "es_admin": es_admin(request),
        },
    )


@requiere_rol()
@require_POST
def bitacora(request, pk):
    clase = obtener_del_colegio_o_404(request, Clase, pk)
    admin_o_responsable(request, clase.taller)
    texto = request.POST.get("texto", "")
    try:
        resultado = servicio_bitacora.guardar(request, clase, texto)
    except (Rechazo, AnioCerrado) as error:
        messages.error(request, str(error))
        return _pantalla_clase(request, clase, texto_bitacora=texto)  # no se pierde lo escrito
    if resultado == "guardada":
        messages.success(request, "Bitácora guardada.")
    elif resultado == "borrada":
        messages.success(request, "Bitácora borrada.")
    else:
        messages.info(request, "La bitácora no tenía cambios.")
    return redirect("clases:asistencia", pk=clase.pk)


app_name = "clases"
urlpatterns = [
    path("taller/<uuid:pk>/", taller, name="taller"),
    path("taller/<uuid:pk>/generar/", generar, name="generar"),
    path("taller/<uuid:pk>/nueva/", nueva, name="nueva"),
    path("taller/<uuid:pk>/resumen/", resumen, name="resumen"),
    path("<uuid:pk>/editar/", editar, name="editar"),
    path("<uuid:pk>/suspender/", suspender, name="suspender"),
    path("<uuid:pk>/reactivar/", reactivar, name="reactivar"),
    path("<uuid:pk>/eliminar/", eliminar, name="eliminar"),
    path("<uuid:pk>/asistencia/", asistencia, name="asistencia"),
    path("<uuid:pk>/bitacora/", bitacora, name="bitacora"),
]
