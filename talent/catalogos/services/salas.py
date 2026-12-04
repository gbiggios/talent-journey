"""Reglas de negocio de salas. Las vistas solo traducen formularios y respuestas (D16)."""

from django.db import IntegrityError, transaction

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento

from ..models import Sala, normalizar_nombre


class NombreDuplicado(Exception):
    """Ya existe una sala con ese nombre en el colegio."""


def _guardar(sala):
    if Sala.objects.filter(nombre_normalizado=normalizar_nombre(sala.nombre)).exclude(pk=sala.pk).exists():
        raise NombreDuplicado
    try:
        with transaction.atomic():
            sala.save()
    except IntegrityError as error:  # carrera entre dos administradores creando el mismo nombre
        raise NombreDuplicado from error


def crear_sala(request, nombre):
    sala = Sala(nombre=nombre)
    _guardar(sala)
    registrar_evento(Evento.Accion.SALA_CREADA, request=request, recurso=sala)
    return sala


def renombrar_sala(request, sala, nombre):
    sala.nombre = nombre
    _guardar(sala)
    registrar_evento(
        Evento.Accion.SALA_EDITADA, request=request, recurso=sala, detalle={"campos": ["nombre"]}
    )
    return sala


def cambiar_estado_sala(request, sala, activa):
    if sala.activa != activa:
        sala.activa = activa
        sala.save(update_fields=["activa", "modificado"])
        accion = Evento.Accion.SALA_REACTIVADA if activa else Evento.Accion.SALA_DESACTIVADA
        registrar_evento(accion, request=request, recurso=sala)
    return sala
