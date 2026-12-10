from django.apps import AppConfig


class ImportacionConfig(AppConfig):
    """Importación desde la v1 (spec 007). Sin modelos: escribe en los de las demás apps."""

    name = "talent.importacion"
    label = "importacion"
    verbose_name = "Importación desde la v1"
