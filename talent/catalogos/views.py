from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from talent.colegios.models import Membresia
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol

from . import services
from .forms import SalaForm
from .models import Sala

ADMIN = Membresia.Rol.ADMIN_COLEGIO
MENSAJE_DUPLICADO = "Ya existe una sala con ese nombre en tu colegio."


@requiere_rol(ADMIN)
def lista(request):
    return render(request, "catalogos/salas/lista.html", {"salas": Sala.objects.all()})


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def nueva(request):
    form = SalaForm(request.POST) if request.method == "POST" else SalaForm()
    if request.method == "POST" and form.is_valid():
        try:
            sala = services.crear_sala(request, form.cleaned_data["nombre"])
        except services.NombreDuplicado:
            form.add_error("nombre", MENSAJE_DUPLICADO)
        else:
            messages.success(request, f"Sala «{sala.nombre}» creada.")
            return redirect("salas:lista")
    return render(request, "catalogos/salas/form.html", {"form": form, "titulo": "Nueva sala"})


@requiere_rol(ADMIN)
@require_http_methods(["GET", "POST"])
def editar(request, pk):
    sala = obtener_del_colegio_o_404(request, Sala, pk)
    form = SalaForm(request.POST) if request.method == "POST" else SalaForm(initial={"nombre": sala.nombre})
    if request.method == "POST" and form.is_valid():
        try:
            services.renombrar_sala(request, sala, form.cleaned_data["nombre"])
        except services.NombreDuplicado:
            form.add_error("nombre", MENSAJE_DUPLICADO)
        else:
            messages.success(request, f"Sala «{sala.nombre}» actualizada.")
            return redirect("salas:lista")
    return render(request, "catalogos/salas/form.html", {"form": form, "titulo": "Editar sala", "sala": sala})


def _cambiar_estado(request, pk, activa):
    sala = obtener_del_colegio_o_404(request, Sala, pk)
    services.cambiar_estado_sala(request, sala, activa)
    texto = "reactivada" if activa else "desactivada"
    if request.htmx:
        return render(request, "catalogos/salas/_fila.html", {"sala": sala, "aviso": f"Sala {texto}."})
    messages.success(request, f"Sala «{sala.nombre}» {texto}.")
    return redirect("salas:lista")


@requiere_rol(ADMIN)
@require_POST
def desactivar(request, pk):
    return _cambiar_estado(request, pk, activa=False)


@requiere_rol(ADMIN)
@require_POST
def reactivar(request, pk):
    return _cambiar_estado(request, pk, activa=True)
