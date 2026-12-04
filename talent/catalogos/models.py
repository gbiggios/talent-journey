from django.db import models

from talent.colegios.models import ColegioModel


def normalizar_nombre(nombre):
    """Clave de unicidad: sin espacios sobrantes y sin distinguir mayúsculas (FR-012)."""
    return " ".join(nombre.split()).casefold()


class Sala(ColegioModel):
    nombre = models.CharField(max_length=80)
    nombre_normalizado = models.CharField(max_length=80, editable=False)
    activa = models.BooleanField(default=True)

    class Meta(ColegioModel.Meta):
        verbose_name = "sala"
        verbose_name_plural = "salas"
        ordering = ["-activa", "nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["colegio", "nombre_normalizado"], name="sala_nombre_unico_por_colegio"
            )
        ]

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        self.nombre = " ".join(self.nombre.split())
        self.nombre_normalizado = normalizar_nombre(self.nombre)
        super().save(*args, **kwargs)
