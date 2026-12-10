"""Talleres, horarios e inscripciones: vistas (spec 003, US3 y US4)."""

import uuid
from urllib.parse import urlencode

from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.urls import path
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from talent.colegios.models import Membresia
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol

from .models import AnioEscolar, BloqueHorario, Inscripcion, Taller
from .services import anios as servicio_anios
from .services import talleres as servicio
from .services.anios import AnioCerrado
from .services.talleres import Rechazo

ADMIN = Membresia.Rol.ADMIN_COLEGIO
POR_PAGINA = 25


class TallerForm(forms.Form):
    nombre = forms.CharField(max_length=100, error_messages={"required": "Escribe el nombre del taller."})
    objetivo = forms.CharField(
        label="Objetivo general",
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 3}),
        error_messages={"required": "Escribe el objetivo general del taller."},
    )
    cupo = forms.IntegerField(label="Cupo (opcional)", min_value=1, max_value=500, required=False)
    sala = forms.ModelChoiceField(queryset=None, error_messages={"required": "Elige una sala."})
    docente = forms.ModelChoiceField(
        queryset=None, label="Docente responsable", error_messages={"required": "Elige un docente."}
    )

    def __init__(self, *args, taller=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Las opciones se calculan aquí (dentro de la petición), nunca al importar:
        # dependen del colegio activo.
        self.fields["sala"].queryset = servicio.salas_disponibles(getattr(taller, "sala", None))
        self.fields["docente"].queryset = servicio.docentes_disponibles(getattr(taller, "docente", None))
        self.fields["docente"].label_from_instance = lambda m: f"{m.usuario.nombre} ({m.get_rol_display()})"


class BloqueForm(forms.Form):
    dia = forms.TypedChoiceField(label="Día", choices=BloqueHorario.Dia.choices, coerce=int)
    inicio = forms.TimeField(widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))
    fin = forms.TimeField(label="Término", widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"))


# --- Talleres ---------------------------------------------------------------------------------------------


@requiere_rol(ADMIN)
def lista(request):
    if "anio" in request.GET:
        elegido = (
            AnioEscolar.objects.filter(pk=request.GET["anio"]).first() if _uuid(request.GET["anio"]) else None
        )
        if elegido:
            servicio_anios.fijar_anio_en_vista(request, elegido)
    anio = servicio_anios.anio_en_vista(request)
    texto, estado = request.GET.get("q", "").strip(), request.GET.get("estado", "todos")
    talleres = Taller.objects.none()
    if anio:
        talleres = (
            anio.talleres.select_related("sala", "docente__usuario")
            .prefetch_related("bloques")
            .annotate(inscritos=Count("inscripciones", filter=Q(inscripciones__activa=True)))
            .order_by("-activo", "nombre")
        )
        if estado in ("activos", "inactivos"):
            talleres = talleres.filter(activo=estado == "activos")
        for palabra in texto.split():
            talleres = talleres.filter(
                Q(nombre__icontains=palabra) | Q(docente__usuario__nombre__icontains=palabra)
            )
    filtros = {k: v for k, v in (("q", texto), ("estado", estado)) if v}
    return render(
        request,
        "catalogos/talleres/lista.html",
        {
            "anio": anio,
            "anios": AnioEscolar.objects.all(),
            "pagina": Paginator(talleres, POR_PAGINA).get_page(request.GET.get("page")),
            "q": texto,
            "estado": estado,
            "filtros": urlencode(filtros),
        },
    )


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def nuevo(request):
    anio = servicio_anios.anio_en_vista(request)
    if anio is None:
        messages.error(request, "Primero crea el año escolar.")
        return redirect("anios:lista")
    if anio.cerrado:
        messages.error(request, str(AnioCerrado()))
        return redirect("talleres:lista")
    form = TallerForm(request.POST) if request.method == "POST" else TallerForm()
    if request.method == "POST" and form.is_valid():
        try:
            taller = servicio.crear_taller(request, anio, form.cleaned_data)
        except Rechazo as error:
            form.add_error("nombre", str(error))
        else:
            messages.success(request, f"Taller «{taller}» creado. Agrega su horario.")
            return redirect("talleres:detalle", pk=taller.pk)
    return render(
        request,
        "catalogos/talleres/form.html",
        {"form": form, "titulo": f"Nuevo taller {anio}", "anio": anio},
    )


@requiere_rol(ADMIN)
def detalle(request, pk, bloque_form=None):
    taller = obtener_del_colegio_o_404(request, Taller, pk)
    inscripciones = (
        taller.inscripciones.filter(activa=True)
        .select_related("estudiante")
        .order_by("estudiante__apellidos", "estudiante__nombres")
    )
    return render(
        request,
        "catalogos/talleres/detalle.html",
        {
            "taller": taller,
            "bloques": taller.bloques.all(),
            "inscripciones": inscripciones,
            "bloque_form": bloque_form or BloqueForm(),
            "editable": not taller.anio.cerrado,
        },
    )


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def editar(request, pk):
    taller = obtener_del_colegio_o_404(request, Taller, pk)
    if taller.anio.cerrado:
        messages.error(request, str(AnioCerrado()))
        return redirect("talleres:detalle", pk=taller.pk)
    if request.method == "POST":
        form = TallerForm(request.POST, taller=taller)
    else:
        form = TallerForm(initial={c: getattr(taller, c) for c in servicio.CAMPOS}, taller=taller)
    if request.method == "POST" and form.is_valid():
        try:
            servicio.editar_taller(request, taller, form.cleaned_data)
        except Rechazo as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Taller «{taller}» actualizado.")
            return redirect("talleres:detalle", pk=taller.pk)
    return render(
        request,
        "catalogos/talleres/form.html",
        {"form": form, "titulo": f"Editar «{taller}»", "taller": taller},
    )


def _estado(request, pk, activo):
    taller = obtener_del_colegio_o_404(request, Taller, pk)
    try:
        servicio.cambiar_estado_taller(request, taller, activo)
    except (Rechazo, AnioCerrado) as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request,
            f"Taller «{taller}» {'reactivado' if activo else 'desactivado (su historial se conserva)'}.",
        )
    return redirect("talleres:detalle", pk=taller.pk)


@requiere_rol(ADMIN)
@require_POST
def desactivar(request, pk):
    return _estado(request, pk, activo=False)


@requiere_rol(ADMIN)
@require_POST
def reactivar(request, pk):
    return _estado(request, pk, activo=True)


# --- Horario ----------------------------------------------------------------------------------------------


@requiere_rol(ADMIN)
@require_POST
def agregar_bloque(request, pk):
    taller = obtener_del_colegio_o_404(request, Taller, pk)
    form = BloqueForm(request.POST)
    if form.is_valid():
        try:
            servicio.agregar_bloque(request, taller, **form.cleaned_data)
        except (Rechazo, AnioCerrado) as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, "Bloque de horario agregado.")
            return redirect("talleres:detalle", pk=taller.pk)
    return detalle(request, pk, bloque_form=form)


@requiere_rol(ADMIN)
@require_POST
def quitar_bloque(request, pk):
    bloque = obtener_del_colegio_o_404(request, BloqueHorario, pk)
    try:
        servicio.quitar_bloque(request, bloque)
    except AnioCerrado as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "Bloque de horario quitado.")
    return redirect("talleres:detalle", pk=bloque.taller_id)


# --- Inscripciones ----------------------------------------------------------------------------------------


@requiere_rol(ADMIN)
@require_GET
def candidatos(request, pk):
    taller = obtener_del_colegio_o_404(request, Taller, pk)
    texto = request.GET.get("q", "").strip()
    resultados = servicio.candidatos(taller, texto) if len(texto) >= 2 else []
    return render(
        request,
        "catalogos/talleres/_candidatos.html",
        {"taller": taller, "candidatos": resultados, "q": texto},
    )


@requiere_rol(ADMIN)
@require_POST
def inscribir(request, pk):
    taller = obtener_del_colegio_o_404(request, Taller, pk)
    estudiante = (
        servicio.estudiante_desde_id(request.POST.get("estudiante"))
        if _uuid(request.POST.get("estudiante"))
        else None
    )
    if estudiante is None:
        messages.error(request, "Elige a un estudiante de la lista.")
        return redirect("talleres:detalle", pk=taller.pk)
    try:
        servicio.inscribir(request, taller, estudiante)
    except (Rechazo, AnioCerrado) as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"{estudiante} quedó inscrita/o en «{taller}».")
    return redirect("talleres:detalle", pk=taller.pk)


@requiere_rol(ADMIN)
@require_POST
def baja_inscripcion(request, pk):
    inscripcion = obtener_del_colegio_o_404(request, Inscripcion, pk)
    try:
        servicio.dar_de_baja(request, inscripcion)
    except AnioCerrado as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"{inscripcion.estudiante} dada/o de baja de «{inscripcion.taller}».")
    return redirect("talleres:detalle", pk=inscripcion.taller_id)


def _uuid(valor):
    try:
        uuid.UUID(str(valor))
    except ValueError:
        return False
    return True


app_name = "talleres"
urlpatterns = [
    path("", lista, name="lista"),
    path("nuevo/", nuevo, name="nuevo"),
    path("<uuid:pk>/", detalle, name="detalle"),
    path("<uuid:pk>/editar/", editar, name="editar"),
    path("<uuid:pk>/desactivar/", desactivar, name="desactivar"),
    path("<uuid:pk>/reactivar/", reactivar, name="reactivar"),
    path("<uuid:pk>/bloques/", agregar_bloque, name="agregar_bloque"),
    path("bloques/<uuid:pk>/quitar/", quitar_bloque, name="quitar_bloque"),
    path("<uuid:pk>/candidatos/", candidatos, name="candidatos"),
    path("<uuid:pk>/inscribir/", inscribir, name="inscribir"),
    path("inscripciones/<uuid:pk>/baja/", baja_inscripcion, name="baja_inscripcion"),
]
