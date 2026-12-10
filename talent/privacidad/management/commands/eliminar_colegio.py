"""Elimina los datos de un colegio al terminar su contrato y emite la constancia (spec 008, US6).

Sin --aplicar, solo prueba.
"""

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from talent.colegios.comandos import colegio_de
from talent.privacidad.services import eliminacion


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument("colegio", help="UUID o nombre exacto del colegio")
        parser.add_argument("--confirmar", required=True, help="El nombre exacto del colegio")
        parser.add_argument(
            "--sin-exporte",
            action="store_true",
            help="Eliminar aunque el colegio no haya descargado su exporte completo",
        )
        parser.add_argument("--constancia", help="Archivo donde guardar la constancia (además de mostrarla)")
        parser.add_argument("--operador", default="", help="Nombre de quien ejecuta, para la constancia")
        parser.add_argument(
            "--aplicar", action="store_true", help="Eliminar. Sin esto todo se revierte al final"
        )

    def handle(self, colegio, confirmar, sin_exporte, constancia, operador, aplicar, **opciones):
        destino = colegio_de(colegio)
        try:
            conteos = eliminacion.eliminar(destino, confirmar, sin_exporte=sin_exporte, aplicar=aplicar)
        except eliminacion.EliminacionInvalida as error:
            raise CommandError(str(error)) from error
        if not aplicar:
            self.stdout.write(f"Prueba sobre {destino}: se eliminarían")
            for nombre, cantidad in conteos.items():
                self.stdout.write(f"  {cantidad:>6}  {nombre}")
            self.stdout.write("No se guardó nada. Repite con --aplicar para eliminar.")
            return
        destino.refresh_from_db()
        texto = eliminacion.constancia(destino, conteos, operador)
        self.stdout.write(texto)
        if constancia:
            Path(constancia).write_text(texto, encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"Constancia guardada en {constancia}."))
