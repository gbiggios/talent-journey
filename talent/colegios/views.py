import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento

from . import panel as panel_servicio
from .middleware import CLAVE_SESION
from .models import Membresia
from .permisos import requiere_rol


@requiere_rol()
def panel(request):
    if request.membresia.rol == Membresia.Rol.ADMIN_COLEGIO:
        indicadores = panel_servicio.indicadores_admin(request)
    else:
        indicadores = panel_servicio.indicadores_docente(request)
    return render(request, "colegios/panel.html", {"i": indicadores})


@login_required
@require_http_methods(["GET", "POST"])
def elegir(request):
    vigentes = (
        Membresia.objects.vigentes()
        .filter(usuario=request.user)
        .select_related("colegio")
        .order_by("colegio__nombre")
    )
    if request.method == "POST":
        colegio_id = request.POST.get("colegio", "")
        membresia = vigentes.filter(colegio_id=colegio_id).first() if _es_uuid(colegio_id) else None
        if membresia is None:
            registrar_evento(
                Evento.Accion.COLEGIO_ELECCION_DENEGADA,
                request=request,
                recurso_tipo="colegio",
                recurso_id=colegio_id[:64],
                resultado=Evento.Resultado.DENEGADO,
            )
            raise PermissionDenied
        anterior = request.session.get(CLAVE_SESION)
        request.session[CLAVE_SESION] = str(membresia.colegio_id)
        accion = Evento.Accion.COLEGIO_CAMBIADO if anterior else Evento.Accion.COLEGIO_ELEGIDO
        registrar_evento(accion, request=request, colegio=membresia.colegio, recurso=membresia.colegio)
        messages.success(request, f"Estás trabajando en {membresia.colegio.nombre}.")
        return redirect("colegios:panel")
    return render(request, "colegios/elegir.html", {"membresias": vigentes})


def _es_uuid(valor):
    try:
        uuid.UUID(valor)
    except ValueError:
        return False
    return True
