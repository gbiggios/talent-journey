"""Estudiantes: vistas (spec 003, US2)."""

from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.urls import path
from django.views.decorators.http import require_http_methods, require_POST

from talent.colegios.models import Membresia
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol
from talent.core import rut as rut_util
from talent.reportes.services import asistencia_estudiante

from .models import Estudiante
from .services import estudiantes as servicio
from .services.limites import LimitePlan

ADMIN = Membresia.Rol.ADMIN_COLEGIO
POR_PAGINA = 50


class EstudianteForm(forms.Form):
    nombres = forms.CharField(max_length=80, error_messages={"required": "Escribe los nombres."})
    apellidos = forms.CharField(max_length=80, error_messages={"required": "Escribe los apellidos."})
    curso = forms.CharField(
        max_length=30,
        help_text="Por ejemplo 5°B o II Medio A.",
        error_messages={"required": "Escribe el curso."},
    )
    rut = forms.CharField(label="RUT (opcional)", max_length=14, required=False)
    correo = forms.EmailField(
        label="Correo institucional (opcional)",
        required=False,
        error_messages={"invalid": "Correo no válido."},
    )

    def clean_rut(self):
        texto = self.cleaned_data["rut"].strip()
        if not texto:
            return None
        try:
            return rut_util.normalizar(texto)
        except rut_util.RutInvalido as error:
            raise forms.ValidationError(str(error)) from error


@requiere_rol(ADMIN)
def lista(request):
    texto = request.GET.get("q", "")
    curso = request.GET.get("curso", "")
    estado = request.GET.get("estado", "activos")
    pagina = Paginator(servicio.buscar(texto, curso, estado), POR_PAGINA).get_page(request.GET.get("page"))
    return render(
        request,
        "catalogos/estudiantes/lista.html",
        {"pagina": pagina, "q": texto, "curso": curso, "estado": estado, "cursos": servicio.cursos()},
    )


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def nuevo(request):
    form = EstudianteForm(request.POST) if request.method == "POST" else EstudianteForm()
    if request.method == "POST" and form.is_valid():
        try:
            estudiante = servicio.crear(request, form.cleaned_data)
        except servicio.RutDuplicado:
            form.add_error("rut", "Ya hay un estudiante con ese RUT en tu colegio.")
        except LimitePlan as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"{estudiante} quedó registrada/o.")
            return redirect("estudiantes:lista")
    return render(request, "catalogos/estudiantes/form.html", {"form": form, "titulo": "Nuevo estudiante"})


def _unicos(pares):
    vistos, salida = set(), []
    for anio, datos in pares:
        if anio.pk not in vistos:
            vistos.add(anio.pk)
            salida.append((anio, datos))
    return salida


@requiere_rol(ADMIN)
def detalle(request, pk):
    estudiante = obtener_del_colegio_o_404(request, Estudiante, pk)
    inscripciones = estudiante.inscripciones.select_related("taller", "taller__anio").order_by(
        "-taller__anio__anio", "taller__nombre"
    )
    por_taller, por_anio = asistencia_estudiante(estudiante, request.colegio.umbral_alerta)
    filas = [(i, por_taller.get(i.taller_id)) for i in inscripciones]
    anios = [
        (i.taller.anio, por_anio[i.taller.anio_id]) for i in inscripciones if i.taller.anio_id in por_anio
    ]
    return render(
        request,
        "catalogos/estudiantes/detalle.html",
        {
            "estudiante": estudiante,
            "filas": filas,
            "anios": _unicos(anios),
            "umbral": request.colegio.umbral_alerta,
            "motivos_bloqueo": Estudiante.MotivoBloqueo.choices,
            "rut": rut_util.formatear(estudiante.rut) if estudiante.rut else "",
        },
    )


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def editar(request, pk):
    estudiante = obtener_del_colegio_o_404(request, Estudiante, pk)
    if estudiante.anonimizado:
        messages.error(request, "Este estudiante fue anonimizado: no tiene datos que editar.")
        return redirect("estudiantes:detalle", pk=estudiante.pk)
    if request.method == "POST":
        form = EstudianteForm(request.POST)
    else:
        inicial = {c: getattr(estudiante, c) for c in servicio.CAMPOS}
        inicial["rut"] = rut_util.formatear(estudiante.rut) if estudiante.rut else ""
        form = EstudianteForm(initial=inicial)
    if request.method == "POST" and form.is_valid():
        try:
            servicio.editar(request, estudiante, form.cleaned_data)
        except servicio.RutDuplicado:
            form.add_error("rut", "Ya hay un estudiante con ese RUT en tu colegio.")
        else:
            messages.success(request, f"Datos de {estudiante} actualizados.")
            return redirect("estudiantes:detalle", pk=estudiante.pk)
    return render(
        request,
        "catalogos/estudiantes/form.html",
        {"form": form, "titulo": "Editar estudiante", "estudiante": estudiante},
    )


def _estado(request, pk, activo):
    estudiante = obtener_del_colegio_o_404(request, Estudiante, pk)
    if estudiante.anonimizado:
        messages.error(request, "Este estudiante fue anonimizado: no se puede reactivar.")
        return redirect("estudiantes:detalle", pk=estudiante.pk)
    try:
        servicio.cambiar_estado(request, estudiante, activo)
    except LimitePlan as error:
        messages.error(request, str(error))
        return redirect("estudiantes:detalle", pk=estudiante.pk)
    messages.success(
        request, f"{estudiante}: {'reactivada/o' if activo else 'desactivada/o (su historial se conserva)'}."
    )
    return redirect("estudiantes:detalle", pk=estudiante.pk)


@requiere_rol(ADMIN)
@require_POST
def desactivar(request, pk):
    return _estado(request, pk, activo=False)


@requiere_rol(ADMIN)
@require_POST
def reactivar(request, pk):
    return _estado(request, pk, activo=True)


app_name = "estudiantes"
urlpatterns = [
    path("", lista, name="lista"),
    path("nuevo/", nuevo, name="nuevo"),
    path("<uuid:pk>/", detalle, name="detalle"),
    path("<uuid:pk>/editar/", editar, name="editar"),
    path("<uuid:pk>/desactivar/", desactivar, name="desactivar"),
    path("<uuid:pk>/reactivar/", reactivar, name="reactivar"),
]
