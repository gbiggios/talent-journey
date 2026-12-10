"""Importa una base SQLite de la v1 a un colegio y año escolar (spec 007, US3). Sin --aplicar, solo prueba."""

import uuid
from datetime import date

from django.core.management.base import BaseCommand, CommandError

from talent.colegios.models import Colegio
from talent.importacion import v1

ETIQUETAS = [
    ("anio_creado", "año escolar creado (cerrado)"),
    ("salas", "salas nuevas"),
    ("docentes", "docentes"),
    ("docentes_nuevos", "cuentas de docente nuevas (sin clave)"),
    ("talleres", "talleres"),
    ("estudiantes", "estudiantes nuevos"),
    ("estudiantes_reutilizados", "estudiantes que ya existían (por RUT)"),
    ("ruts_invalidos", "RUT inválidos (el estudiante queda sin RUT)"),
    ("correos_invalidos", "correos inválidos (quedan sin correo)"),
    ("inscripciones", "inscripciones"),
    ("clases", "clases"),
    ("clases_duplicadas", "clases repetidas el mismo día (unidas)"),
    ("asistencias", "asistencias"),
    ("asistencias_omitidas", "asistencias omitidas"),
    ("bitacoras", "bitácoras (cifradas)"),
    ("bitacoras_a_revisar", "bitácoras que nombran a un inscrito (revisarlas)"),
    ("planificaciones", "planificaciones (en borrador)"),
]


def _fecha(texto):
    try:
        return date.fromisoformat(texto)
    except ValueError as error:
        raise CommandError(f"Fecha inválida: {texto} (usa AAAA-MM-DD).") from error


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, parser):
        parser.add_argument("ruta", help="Archivo .db de la v1 (se abre en solo lectura)")
        parser.add_argument("--colegio", required=True, help="UUID o nombre exacto del colegio destino")
        parser.add_argument("--anio", type=int, required=True, help="Año escolar destino, por ejemplo 2024")
        parser.add_argument("--inicio", help="Inicio del año si hay que crearlo (por defecto 1 de marzo)")
        parser.add_argument(
            "--termino", help="Término del año si hay que crearlo (por defecto 15 de diciembre)"
        )
        parser.add_argument(
            "--aplicar", action="store_true", help="Guardar. Sin esto todo se revierte al final"
        )

    def handle(self, ruta, colegio, anio, inicio, termino, aplicar, **opciones):
        destino = self._colegio(colegio)
        inicio = _fecha(inicio) if inicio else date(anio, 3, 1)
        termino = _fecha(termino) if termino else date(anio, 12, 15)
        if inicio >= termino:
            raise CommandError("El inicio del año debe ser anterior a su término.")
        try:
            conexion = v1.abrir(ruta)
            try:
                resumen = v1.importar(conexion, destino, anio, inicio, termino, aplicar=aplicar)
            finally:
                conexion.close()
        except v1.ImportacionInvalida as error:
            raise CommandError(str(error)) from error
        self.stdout.write(f"Importación de la v1 a {destino} · año {anio}")
        for clave, etiqueta in ETIQUETAS:
            if resumen.conteos.get(clave):
                self.stdout.write(f"  {resumen.conteos[clave]:>6}  {etiqueta}")
        for aviso in resumen.avisos:
            self.stdout.write(self.style.WARNING(f"  Aviso: {aviso}"))
        if aplicar:
            self.stdout.write(self.style.SUCCESS("Importación aplicada."))
        else:
            self.stdout.write("Prueba: no se guardó nada. Repite con --aplicar para importar.")

    def _colegio(self, texto):
        try:
            consulta = Colegio.objects.filter(pk=uuid.UUID(texto))
        except ValueError:
            consulta = Colegio.objects.filter(nombre=texto)
        destino = consulta.first()
        if destino is None:
            raise CommandError(f"No existe el colegio «{texto}».")
        return destino
