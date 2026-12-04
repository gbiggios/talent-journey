from django.core.management.base import BaseCommand

from talent.core.cifrado import nueva_llave


class Command(BaseCommand):
    help = "Genera una llave nueva para CIFRADO_LLAVES (plan §7). Guárdala fuera del repositorio."

    def handle(self, *args, **options):
        self.stdout.write(nueva_llave())
