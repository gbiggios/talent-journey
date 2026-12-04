"""Planificación mensual del taller y su revisión (spec 005, US1 y US2)."""

import uuid

from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import path
from django.views.decorators.http import require_http_methods, require_POST

from talent.catalogos.models import AnioEscolar, Taller
from talent.catalogos.services import anios as servicio_anios
from talent.catalogos.services.anios import AnioCerrado
from talent.catalogos.services.talleres import Rechazo
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol

from .acceso import ADMIN, admin_o_responsable, es_admin
from .models import LARGO_OBSERVACION, LARGO_TEXTO, Planificacion
from .services import planificaciones as servicio
from .services.textos import TextoIdentifica

AVISO = "No identifiques a estudiantes por su nombre ni registres información de salud."


def _texto(etiqueta, ayuda):
    return forms.CharField(
        label=etiqueta,
        required=False,
        max_length=LARGO_TEXTO,
        help_text=ayuda,
        widget=forms.Textarea(attrs={"rows": 4}),
    )


class PlanificacionForm(forms.Form):
    mes = forms.TypedChoiceField(coerce=int, choices=(), error_messages={"required": "Elige el mes."})
    habilidades = _texto("Habilidades", "Qué habilidades se trabajarán en el mes.")
    recursos = _texto("Recursos", "Materiales, espacios o apoyos que se usarán.")
    actividades = _texto("Actividades", "Las actividades del mes, por semana o en orden.")

    def __init__(self, *args, meses=None, **kwargs):
        super().__init__(*args, **kwargs)
        if meses is None:  # al editar, el mes no cambia
            del self.fields["mes"]
        else:
            self.fields["mes"].choices = meses


class DevolverForm(forms.Form):
    observacion = forms.CharField(
        label="Observación para el docente",
        max_length=LARGO_OBSERVACION,
        widget=forms.Textarea(attrs={"rows": 3}),
        error_messages={"required": "Escribe la observación: es lo que el docente verá para corregir."},
    )


def _rechazo_en_form(form, error):
    campo = error.campo if isinstance(error, TextoIdentifica) and error.campo in form.fields else None
    form.add_error(campo, str(error))


# --- Grilla de la administradora -------------------------------------------------------------------------


@requiere_rol(ADMIN)
def grilla(request):
    elegido = request.GET.get("anio", "")
    if elegido and _uuid(elegido):
        anio = AnioEscolar.objects.filter(pk=elegido).first()
        if anio:
            servicio_anios.fijar_anio_en_vista(request, anio)
    anio = servicio_anios.anio_en_vista(request)
    estado = request.GET.get("estado", "")
    contexto = {"anio": anio, "anios": AnioEscolar.objects.all(), "estado": estado}
    if anio:
        contexto["meses"], contexto["filas"] = servicio.grilla(anio)
        contexto["por_revisar"] = (
            Planificacion.objects.filter(taller__anio=anio, estado=Planificacion.Estado.ENVIADA)
            .select_related("taller")
            .order_by("mes", "taller__nombre")
        )
    return render(request, "clases/planificaciones/grilla.html", contexto)


# --- Planificaciones de un taller -------------------------------------------------------------------------


@requiere_rol()
def taller(request, pk):
    taller_ = obtener_del_colegio_o_404(request, Taller, pk)
    admin_o_responsable(request, taller_)
    planes = {p.mes: p for p in taller_.planificaciones.all()}
    meses = [(m, nombre, planes.get(m)) for m, nombre in servicio.grilla_meses(taller_.anio)]
    return render(
        request,
        "clases/planificaciones/taller.html",
        {
            "taller": taller_,
            "meses": meses,
            "editable": not taller_.anio.cerrado and taller_.activo,
            "es_admin": es_admin(request),
        },
    )


@requiere_rol()
@require_http_methods(["GET", "POST"])
def nueva(request, pk):
    taller_ = obtener_del_colegio_o_404(request, Taller, pk)
    admin_o_responsable(request, taller_)
    libres = servicio.meses_libres(taller_)
    if taller_.anio.cerrado or not libres:
        messages.error(
            request,
            str(AnioCerrado()) if taller_.anio.cerrado else "Todos los meses ya tienen planificación.",
        )
        return redirect("planificaciones:taller", pk=taller_.pk)
    if request.method == "POST":
        form = PlanificacionForm(request.POST, meses=libres)
        if form.is_valid():
            datos = form.cleaned_data
            try:
                plan = servicio.crear(request, taller_, datos.pop("mes"), datos)
            except (Rechazo, AnioCerrado) as error:
                _rechazo_en_form(form, error)
            else:
                messages.success(
                    request, f"Planificación de {plan.get_mes_display().lower()} guardada como borrador."
                )
                return redirect("planificaciones:detalle", pk=plan.pk)
    else:
        form = PlanificacionForm(meses=libres, initial={"mes": request.GET.get("mes")})
    return render(
        request,
        "clases/planificaciones/form.html",
        {
            "form": form,
            "taller": taller_,
            "titulo": f"Nueva planificación de {taller_.nombre}",
            "aviso": AVISO,
        },
    )


def _plan(request, pk):
    plan = obtener_del_colegio_o_404(request, Planificacion, pk)
    admin_o_responsable(request, plan.taller)
    return plan


@requiere_rol()
def detalle(request, pk, devolver_form=None):
    plan = _plan(request, pk)
    return render(
        request,
        "clases/planificaciones/detalle.html",
        {
            "plan": plan,
            "es_admin": es_admin(request),
            "cerrado": plan.taller.anio.cerrado,
            "devolver_form": devolver_form or DevolverForm(),
        },
    )


@requiere_rol()
@require_http_methods(["GET", "POST"])
def editar(request, pk):
    plan = _plan(request, pk)
    if not plan.editable or plan.taller.anio.cerrado:
        messages.error(request, "Esta planificación no se puede editar en su estado actual.")
        return redirect("planificaciones:detalle", pk=plan.pk)
    if request.method == "POST":
        form = PlanificacionForm(request.POST)
        if form.is_valid():
            try:
                servicio.editar(request, plan, form.cleaned_data)
            except (Rechazo, AnioCerrado) as error:
                _rechazo_en_form(form, error)
            else:
                messages.success(request, "Cambios guardados.")
                return redirect("planificaciones:detalle", pk=plan.pk)
    else:
        form = PlanificacionForm(initial={c: getattr(plan, c) for c in servicio.CAMPOS})
    return render(
        request,
        "clases/planificaciones/form.html",
        {
            "form": form,
            "taller": plan.taller,
            "plan": plan,
            "titulo": f"Planificación de {plan.get_mes_display().lower()}: {plan.taller.nombre}",
            "aviso": AVISO,
        },
    )


def _transicion(request, pk, hacer, exito):
    plan = _plan(request, pk)
    try:
        resultado = hacer(plan)
    except (Rechazo, AnioCerrado) as error:
        messages.error(request, str(error))
        return None
    messages.success(request, exito)
    return resultado


@requiere_rol()
@require_POST
def enviar(request, pk):
    _transicion(request, pk, lambda p: servicio.enviar(request, p), "Planificación enviada a revisión.")
    return redirect("planificaciones:detalle", pk=pk)


@requiere_rol()
@require_POST
def eliminar(request, pk):
    taller_ = _transicion(request, pk, lambda p: servicio.eliminar(request, p), "Borrador eliminado.")
    if taller_ is None:
        return redirect("planificaciones:detalle", pk=pk)
    return redirect("planificaciones:taller", pk=taller_.pk)


@requiere_rol(ADMIN)
@require_POST
def aprobar(request, pk):
    _transicion(request, pk, lambda p: servicio.aprobar(request, p), "Planificación aprobada.")
    return redirect("planificaciones:detalle", pk=pk)


@requiere_rol(ADMIN)
@require_POST
def devolver(request, pk):
    plan = _plan(request, pk)
    form = DevolverForm(request.POST)
    if form.is_valid():
        try:
            servicio.devolver(request, plan, form.cleaned_data["observacion"])
        except (Rechazo, AnioCerrado) as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, "Planificación devuelta con observaciones.")
            return redirect("planificaciones:detalle", pk=plan.pk)
    return detalle(request, pk, devolver_form=form)


def _uuid(valor):
    try:
        uuid.UUID(str(valor))
    except ValueError:
        return False
    return True


app_name = "planificaciones"
urlpatterns = [
    path("", grilla, name="grilla"),
    path("taller/<uuid:pk>/", taller, name="taller"),
    path("taller/<uuid:pk>/nueva/", nueva, name="nueva"),
    path("<uuid:pk>/", detalle, name="detalle"),
    path("<uuid:pk>/editar/", editar, name="editar"),
    path("<uuid:pk>/enviar/", enviar, name="enviar"),
    path("<uuid:pk>/eliminar/", eliminar, name="eliminar"),
    path("<uuid:pk>/aprobar/", aprobar, name="aprobar"),
    path("<uuid:pk>/devolver/", devolver, name="devolver"),
]
