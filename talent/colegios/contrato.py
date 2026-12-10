"""Contrato de encargo de tratamiento (plan §9.1; spec 009, R1).

El texto vive en `templates/legal/contrato_encargo.html`. Cambiar `CONTRATO_VERSION` obliga a todos los
colegios a aceptarlo de nuevo.
"""

from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento

CONTRATO_VERSION = "2026-12-borrador"


def aceptado(colegio):
    return colegio.contrato_version == CONTRATO_VERSION


def aceptar(request, colegio):
    colegio.contrato_version = CONTRATO_VERSION
    colegio.contrato_aceptado_en = timezone.now()
    colegio.contrato_aceptado_por = request.user
    colegio.save(update_fields=["contrato_version", "contrato_aceptado_en", "contrato_aceptado_por"])
    # La IP queda en el evento; el historial de versiones aceptadas es la auditoría.
    registrar_evento(Evento.Accion.CONTRATO_ACEPTADO, request=request, detalle={"version": CONTRATO_VERSION})
