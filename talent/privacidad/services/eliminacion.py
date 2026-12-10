"""Eliminación de los datos de un colegio al terminar el contrato (plan §7; spec 008, US6; research R7).

El colegio queda como "eliminado" porque la auditoría (inmutable) lo referencia; las cuentas que solo eran
suyas aparecen como actor en esa auditoría, así que se vacían en vez de borrarse.
"""

from axes.models import AccessAttempt, AccessFailureLog, AccessLog
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import AnioEscolar, BloqueHorario, Estudiante, Inscripcion, Sala, Taller
from talent.clases.models import Asistencia, Bitacora, Clase, PeriodoSinClases, Planificacion
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Colegio, Invitacion, Membresia
from talent.cuentas.models import CodigoRecuperacion, DispositivoTOTP

# Orden de borrado: primero lo que depende de lo demás (las FK son PROTECT).
ORDEN = [
    Asistencia,
    Bitacora,
    Planificacion,
    Clase,
    PeriodoSinClases,
    Inscripcion,
    BloqueHorario,
    Taller,
    Estudiante,
    AnioEscolar,
    Sala,
    Invitacion,
]


class EliminacionInvalida(Exception):
    pass


def _validar(colegio, confirmacion, sin_exporte):
    if colegio.estado == Colegio.Estado.ELIMINADO:
        raise EliminacionInvalida("Los datos de ese colegio ya fueron eliminados.")
    if colegio.estado != Colegio.Estado.SUSPENDIDO:
        raise EliminacionInvalida("Primero suspende el colegio (fin del contrato) en el panel de plataforma.")
    if confirmacion != colegio.nombre:
        raise EliminacionInvalida("La confirmación debe ser el nombre exacto del colegio.")
    exportado = Evento.objects.filter(
        colegio=colegio, accion=Evento.Accion.EXPORTE_COMPLETO, resultado=Evento.Resultado.OK
    ).exists()
    if not exportado and not sin_exporte:
        raise EliminacionInvalida(
            "El colegio nunca descargó su exporte completo. Si lo entregaste por otra vía o el colegio "
            "renunció a él por escrito, repite con --sin-exporte."
        )


def _vaciar_cuenta(usuario):
    correo = usuario.email
    usuario.email = f"eliminada-{usuario.pk}@cuentas.invalid"
    usuario.nombre = "Cuenta eliminada"
    usuario.is_active = False
    usuario.version_sesion += 1  # cierra cualquier sesión abierta
    usuario.set_unusable_password()
    usuario.save()
    DispositivoTOTP.objects.filter(usuario=usuario).delete()
    CodigoRecuperacion.objects.filter(usuario=usuario).delete()
    for modelo in (
        AccessAttempt,
        AccessFailureLog,
        AccessLog,
    ):  # django-axes guarda el correo usado al entrar
        modelo.objects.filter(username__iexact=correo).delete()


def eliminar(colegio, confirmacion, sin_exporte=False, aplicar=False):
    """`conteos` de lo eliminado; sin `aplicar` todo se revierte al final."""
    _validar(colegio, confirmacion, sin_exporte)
    conteos = {}
    with transaction.atomic():
        with en_colegio(colegio):
            for modelo in ORDEN:
                consulta = modelo.objects.all()
                conteos[str(modelo._meta.verbose_name_plural)] = consulta.count()
                consulta.delete()
        usuarios = list(get_user_model().objects.filter(membresias__colegio=colegio).distinct())
        conteos["membresías"] = Membresia.objects.filter(colegio=colegio).delete()[0]
        vaciadas = [u for u in usuarios if not u.is_staff and not u.membresias.exists()]
        for usuario in vaciadas:
            _vaciar_cuenta(usuario)
        conteos["cuentas anonimizadas"] = len(vaciadas)
        colegio.estado, colegio.eliminado_en = Colegio.Estado.ELIMINADO, timezone.now()
        colegio.save(update_fields=["estado", "eliminado_en"])
        if aplicar:
            registrar_evento(
                Evento.Accion.COLEGIO_ELIMINADO, colegio=colegio, recurso=colegio, detalle=conteos
            )
        else:
            transaction.set_rollback(True)
    return conteos


def constancia(colegio, conteos, operador=""):
    lineas = [
        "CONSTANCIA DE ELIMINACIÓN DE DATOS",
        "",
        f"Colegio: {colegio.nombre} ({colegio.pk})",
        f"Fecha: {timezone.localtime():%d-%m-%Y %H:%M}",
        f"Operador: {operador or 'operador de la plataforma Talent Journey'}",
        "",
        "Se eliminaron de la base de datos de producción los siguientes registros del colegio:",
        *(f"  - {nombre}: {cantidad}" for nombre, cantidad in conteos.items()),
        "",
        "Las cuentas que solo pertenecían a este colegio quedaron sin datos personales y sin acceso.",
        "Se conserva el registro de auditoría, que no contiene datos de estudiantes. Los respaldos",
        "cifrados que aún contengan estos datos se destruyen al cumplir su retención de 30 días.",
    ]
    return "\n".join(lineas) + "\n"
