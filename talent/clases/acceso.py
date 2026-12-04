"""Quién puede ver y registrar lo de un taller: la administradora o su docente responsable (spec 004, R8)."""

from django.http import Http404

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.colegios.models import Membresia

ADMIN = Membresia.Rol.ADMIN_COLEGIO


def es_admin(request):
    return request.membresia.rol == ADMIN


def admin_o_responsable(request, taller):
    """Cualquier otra persona del colegio recibe 404, como si el taller no existiera, y queda auditado."""
    if es_admin(request) or taller.docente_id == request.membresia.pk:
        return
    registrar_evento(
        Evento.Accion.ACCESO_ROL_DENEGADO,
        request=request,
        recurso=taller,
        resultado=Evento.Resultado.DENEGADO,
    )
    raise Http404
