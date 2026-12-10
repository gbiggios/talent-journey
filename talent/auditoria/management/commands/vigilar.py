"""Revisa la auditoría reciente y avisa al operador de lo que el plan pide vigilar (plan §8; spec 010, R7).

Pensado para correr cada hora (temporizador systemd). Sin alertas no envía nada.
"""

from collections import Counter
from datetime import timedelta

from django.core.mail import mail_admins
from django.core.management.base import BaseCommand
from django.utils import timezone

from talent.auditoria.models import Evento

A = Evento.Accion
LOGINS_FALLIDOS = 10
EXPORTES = 5
ACCESOS_AJENOS = 10
SIEMPRE = {
    A.CUENTA_BLOQUEADA: "cuenta bloqueada por intentos",
    A.EXPORTE_COMPLETO: "exporte completo de un colegio",
    A.SOPORTE_INICIADO: "acceso de soporte iniciado",
    A.SOPORTE_DENEGADO: "acción rechazada en modo soporte",
    A.COLEGIO_ELIMINADO: "datos de un colegio eliminados",
    A.LLAVES_ROTADAS: "llaves de cifrado rotadas",
    A.IMPORTACION_V1: "importación desde la v1",
}
EXPORTES_ACCIONES = [A.EXPORTE_DESCARGADO, A.DATOS_TITULAR_EXPORTADOS, A.EXPORTE_COMPLETO]


def alertas(desde):
    """Textos de alerta desde `desde`. Sin nombres de estudiantes: solo IP, correo del actor y conteos."""
    eventos = Evento.objects.filter(fecha__gte=desde).select_related("actor", "colegio")
    resultado = []

    fallidos = Counter(e.ip for e in eventos if e.accion == A.SESION_FALLIDA)
    resultado += [
        f"Ráfaga de inicios de sesión fallidos: {n} desde {ip or 'IP desconocida'}."
        for ip, n in fallidos.items()
        if n >= LOGINS_FALLIDOS
    ]
    exportes = Counter(e.actor.email for e in eventos if e.accion in EXPORTES_ACCIONES and e.actor)
    resultado += [f"Exportes masivos: {n} de {correo}." for correo, n in exportes.items() if n >= EXPORTES]
    ajenos = Counter(
        e.actor.email if e.actor else e.ip for e in eventos if e.accion == A.ACCESO_OTRO_COLEGIO_DENEGADO
    )
    resultado += [
        f"Posible enumeración entre colegios: {n} accesos denegados de {quien}."
        for quien, n in ajenos.items()
        if n >= ACCESOS_AJENOS
    ]
    # Agrupadas por acción, quién y dónde: nueve bloqueos seguidos son una alerta, no nueve (simulacro).
    siempre, ultima = Counter(), {}
    for evento in eventos:
        if evento.accion in SIEMPRE:
            quien = evento.actor.email if evento.actor else (evento.ip or "plataforma")
            clave = (evento.accion, quien, f" en {evento.colegio}" if evento.colegio else "")
            siempre[clave] += 1
            ultima[clave] = max(ultima.get(clave, evento.fecha), evento.fecha)
    for (accion, quien, donde), n in siempre.items():
        cuando = timezone.localtime(ultima[(accion, quien, donde)]).strftime("%d-%m-%Y %H:%M")
        veces = "1 vez" if n == 1 else f"{n} veces"
        resultado.append(f"{SIEMPRE[accion].capitalize()}{donde} ({quien}): {veces}, la última el {cuando}.")
    return resultado


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument("--minutos", type=int, default=60, help="Ventana que se revisa (por defecto 60)")

    def handle(self, minutos, **opciones):
        desde = timezone.now() - timedelta(minutes=minutos)
        encontradas = alertas(desde)
        if not encontradas:
            self.stdout.write(f"Sin alertas en los últimos {minutos} minutos.")
            return
        cuerpo = "\n".join(f"- {a}" for a in encontradas)
        mail_admins(f"{len(encontradas)} alertas de seguridad", f"Últimos {minutos} minutos:\n\n{cuerpo}\n")
        self.stdout.write(self.style.WARNING(cuerpo))
