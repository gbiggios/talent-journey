from django.apps import AppConfig


class PrivacidadConfig(AppConfig):
    """Derechos de los titulares y ciclo de vida de los datos (spec 008). Sin modelos propios."""

    name = "talent.privacidad"
    label = "privacidad"
    verbose_name = "Privacidad y ciclo de vida"
