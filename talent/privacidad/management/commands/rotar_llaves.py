"""Vuelve a cifrar todos los campos cifrados con la llave principal y recalcula los índices de RUT (spec 008,
US7).

Uso: poner la llave nueva primera en CIFRADO_LLAVES (y/o cambiar INDICE_CIEGO_LLAVE), correr con --aplicar y
después retirar la llave antigua. Sin --aplicar, solo prueba.
"""

from django.core.management.base import BaseCommand

from talent.privacidad.services import llaves


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument(
            "--aplicar", action="store_true", help="Guardar. Sin esto todo se revierte al final"
        )

    def handle(self, aplicar, **opciones):
        conteos = llaves.rotar(aplicar=aplicar)
        self.stdout.write(
            f"{conteos['estudiantes']} estudiantes con RUT o correo, {conteos['notas']} notas, "
            f"{conteos['bitacoras']} bitácoras y {conteos['secretos_mfa']} secretos de verificación "
            "en dos pasos."
        )
        self.stdout.write(
            self.style.SUCCESS("Llaves rotadas: ya puedes retirar la llave antigua de CIFRADO_LLAVES.")
            if aplicar
            else "Prueba: no se guardó nada. Repite con --aplicar."
        )
