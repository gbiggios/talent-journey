"""Bitácora de la clase (spec 005, US3; research R5). El texto va cifrado y nunca a la auditoría."""

from django.db import transaction

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.services.talleres import Rechazo

from ..models import LARGO_TEXTO, Bitacora, Clase
from .asistencia import validar_registrable
from .textos import revisar


@transaction.atomic
def guardar(request, clase, texto):
    """Guarda, edita o, si el texto viene vacío, borra la bitácora. Devuelve "guardada", "borrada" o None."""
    clase = Clase.objects.select_for_update().select_related("taller__anio").get(pk=clase.pk)
    validar_registrable(clase)
    texto = (texto or "").strip()
    if len(texto) > LARGO_TEXTO:
        raise Rechazo(f"La bitácora no puede superar {LARGO_TEXTO} caracteres.")
    existente = Bitacora.objects.filter(clase=clase).first()
    if not texto:
        if existente is None:
            return None
        existente.delete()
        registrar_evento(Evento.Accion.BITACORA_BORRADA, request=request, recurso=clase)
        return "borrada"
    revisar(clase.taller, texto=texto)
    if existente is not None and existente.texto == texto:
        return None
    if existente is None:
        Bitacora.objects.create(clase=clase, texto=texto, escrita_por=request.user)
    else:
        existente.texto, existente.escrita_por = texto, request.user
        existente.save()
    registrar_evento(
        Evento.Accion.BITACORA_GUARDADA, request=request, recurso=clase, detalle={"nueva": existente is None}
    )
    return "guardada"
