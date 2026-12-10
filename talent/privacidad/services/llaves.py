"""Rotación de llaves (plan §7; spec 008, US7; research R8).

MultiFernet descifra con cualquier llave de `CIFRADO_LLAVES` y cifra con la primera: volver a escribir cada
valor lo deja con la llave principal. El índice ciego del RUT se recalcula siempre desde el RUT descifrado,
así que sirve también para cambiar `INDICE_CIEGO_LLAVE`.
"""

from django.db import transaction
from django.db.models import Q

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import Estudiante, indice_rut
from talent.clases.models import Asistencia, Bitacora
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Colegio
from talent.cuentas.models import DispositivoTOTP


def rotar(aplicar=False):
    conteos = {"estudiantes": 0, "notas": 0, "bitacoras": 0, "secretos_mfa": 0}
    with transaction.atomic():
        for colegio in Colegio.objects.all():
            with en_colegio(colegio):
                for e in Estudiante.objects.filter(Q(rut__isnull=False) | Q(correo__isnull=False)):
                    Estudiante.objects.filter(pk=e.pk).update(
                        rut=e.rut,
                        correo=e.correo,
                        rut_indice=indice_rut(colegio.pk, e.rut) if e.rut else None,
                    )
                    conteos["estudiantes"] += 1
                for a in Asistencia.objects.filter(nota__isnull=False).only("pk", "nota"):
                    Asistencia.objects.filter(pk=a.pk).update(nota=a.nota)
                    conteos["notas"] += 1
                for b in Bitacora.objects.only("pk", "texto"):
                    Bitacora.objects.filter(pk=b.pk).update(texto=b.texto)
                    conteos["bitacoras"] += 1
        for d in DispositivoTOTP.objects.only("pk", "secreto"):
            DispositivoTOTP.objects.filter(pk=d.pk).update(secreto=d.secreto)
            conteos["secretos_mfa"] += 1
        if aplicar:
            registrar_evento(Evento.Accion.LLAVES_ROTADAS, detalle=conteos)
        else:
            transaction.set_rollback(True)
    return conteos
