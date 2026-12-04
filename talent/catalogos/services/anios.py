"""Año escolar (spec 003, US1): crear, activar, año en vista y solo lectura de los años cerrados."""

from django.db import IntegrityError, transaction

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento

from ..models import AnioEscolar

CLAVE_ANIO_VISTA = "anio_vista"


class AnioCerrado(Exception):
    """El año está cerrado: sus talleres e inscripciones son de solo lectura (FR-003)."""

    def __str__(self):
        return "Ese año escolar está cerrado: solo se puede consultar."


class AnioDuplicado(Exception):
    pass


def anio_activo():
    return AnioEscolar.objects.filter(estado=AnioEscolar.Estado.ACTIVO).first()


def anio_en_vista(request):
    """El año elegido en el selector (validado contra el colegio activo) o, si no hay, el activo."""
    elegido = request.session.get(CLAVE_ANIO_VISTA)
    if elegido:
        anio = AnioEscolar.objects.filter(pk=elegido).first()
        if anio is not None:
            return anio
        request.session.pop(CLAVE_ANIO_VISTA, None)
    return anio_activo() or AnioEscolar.objects.first()


def fijar_anio_en_vista(request, anio):
    request.session[CLAVE_ANIO_VISTA] = str(anio.pk)


def exigir_editable(anio):
    if anio.cerrado:
        raise AnioCerrado


def crear_anio(request, anio, inicio, termino):
    if AnioEscolar.objects.filter(anio=anio).exists():
        raise AnioDuplicado
    try:
        with transaction.atomic():
            nuevo = AnioEscolar.objects.create(anio=anio, inicio=inicio, termino=termino)
    except IntegrityError as error:
        raise AnioDuplicado from error
    registrar_evento(Evento.Accion.ANIO_CREADO, request=request, recurso=nuevo)
    return nuevo


@transaction.atomic
def activar(request, anio):
    """Activa el año y cierra el que estaba activo (FR-002). Un año cerrado no se reabre."""
    list(AnioEscolar.objects.select_for_update())  # serializa las activaciones del colegio
    anio.refresh_from_db()
    if anio.estado == AnioEscolar.Estado.ACTIVO:
        return anio
    exigir_editable(anio)
    AnioEscolar.objects.filter(estado=AnioEscolar.Estado.ACTIVO).update(estado=AnioEscolar.Estado.CERRADO)
    anio.estado = AnioEscolar.Estado.ACTIVO
    anio.save(update_fields=["estado", "modificado"])
    request.session.pop(CLAVE_ANIO_VISTA, None)
    registrar_evento(Evento.Accion.ANIO_ACTIVADO, request=request, recurso=anio)
    return anio


def anio_origen_para_copiar(destino):
    """El activo o, si no hay, el cerrado más reciente (distinto del destino)."""
    candidatos = AnioEscolar.objects.exclude(pk=destino.pk).exclude(estado=AnioEscolar.Estado.PREPARACION)
    return candidatos.filter(estado=AnioEscolar.Estado.ACTIVO).first() or candidatos.order_by("-anio").first()
