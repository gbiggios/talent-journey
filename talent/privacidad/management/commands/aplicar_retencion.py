"""Aplica la retención de datos de cada colegio (spec 008, US4). Sin --aplicar, solo prueba."""

from django.core.management.base import BaseCommand

from talent.colegios.comandos import colegio_de
from talent.colegios.models import Colegio
from talent.privacidad.services import retencion


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument(
            "--colegio", help="UUID o nombre exacto; por defecto, todos los colegios vigentes"
        )
        parser.add_argument(
            "--aplicar", action="store_true", help="Guardar. Sin esto todo se revierte al final"
        )

    def handle(self, colegio, aplicar, **opciones):
        colegios = (
            [colegio_de(colegio)]
            if colegio
            else Colegio.objects.exclude(estado=Colegio.Estado.ELIMINADO).order_by("nombre")
        )
        for destino in colegios:
            conteos = retencion.aplicar(destino, aplicar=aplicar)
            if not conteos["anios"]:
                self.stdout.write(
                    f"{destino}: ningún año vencido (retención {destino.retencion_anios} años)."
                )
                continue
            anios = ", ".join(map(str, conteos["anios"]))
            self.stdout.write(
                f"{destino}: años vencidos {anios} · {conteos['estudiantes']} estudiantes anonimizados, "
                f"{conteos['bitacoras']} bitácoras y {conteos['planificaciones']} planificaciones borradas, "
                f"{conteos['notas']} notas borradas."
            )
        self.stdout.write(
            self.style.SUCCESS("Retención aplicada.")
            if aplicar
            else "Prueba: no se guardó nada. Repite con --aplicar."
        )
