from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import redirect

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento

from .contexto import plataforma


def requiere_rol(*roles):
    """La vista exige sesión, un colegio activo y uno de los roles indicados en ese colegio."""

    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.membresia is None:
                return redirect("colegios:elegir")
            if roles and request.membresia.rol not in roles:
                registrar_evento(
                    Evento.Accion.ACCESO_ROL_DENEGADO,
                    request=request,
                    resultado=Evento.Resultado.DENEGADO,
                    detalle={"ruta": request.resolver_match.view_name if request.resolver_match else ""},
                )
                raise PermissionDenied
            return vista(request, *args, **kwargs)

        return envoltura

    return decorador


def obtener_del_colegio_o_404(request, modelo, pk):
    """Obtiene un objeto del colegio activo. Si es de otro colegio responde 404 (igual que si no existiera) y
    deja el intento en la auditoría."""
    try:
        return modelo.objects.get(pk=pk)
    except modelo.DoesNotExist:
        with plataforma():  # ¿existe en otro colegio? Solo para auditarlo (la base lo oculta por RLS)
            ajeno = modelo.sin_aislamiento.filter(pk=pk).exists()
        if ajeno:
            registrar_evento(
                Evento.Accion.ACCESO_OTRO_COLEGIO_DENEGADO,
                request=request,
                recurso_tipo=modelo._meta.model_name,
                recurso_id=str(pk),
                resultado=Evento.Resultado.DENEGADO,
            )
        raise Http404 from None
