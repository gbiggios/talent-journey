from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from talent.catalogos.models import AnioEscolar, Estudiante, Taller
from talent.colegios.models import ColegioModel
from talent.core.cifrado import CampoCifrado


class PeriodoSinClases(ColegioModel):
    """Feriado o vacaciones del año escolar: ahí no se generan clases (research R2)."""

    anio = models.ForeignKey(AnioEscolar, on_delete=models.PROTECT, related_name="periodos_sin_clases")
    desde = models.DateField()
    hasta = models.DateField()
    descripcion = models.CharField("descripción", max_length=80)

    class Meta(ColegioModel.Meta):
        verbose_name = "período sin clases"
        verbose_name_plural = "períodos sin clases"
        ordering = ["desde"]
        constraints = [
            models.CheckConstraint(condition=Q(desde__lte=F("hasta")), name="periodo_desde_antes_de_hasta")
        ]

    def __str__(self):
        return self.descripcion


class Clase(ColegioModel):
    class Motivo(models.TextChoices):
        FERIADO = "feriado", "Feriado o día sin clases"
        ACTIVIDAD = "actividad", "Actividad del colegio"
        DOCENTE = "docente", "Ausencia del docente"
        CLIMA = "clima", "Clima o fuerza mayor"
        OTRO = "otro", "Otro"

    taller = models.ForeignKey(Taller, on_delete=models.PROTECT, related_name="clases")
    fecha = models.DateField()
    inicio = models.TimeField()
    fin = models.TimeField()
    suspendida = models.BooleanField(default=False)
    motivo_suspension = models.CharField(
        "motivo de la suspensión", max_length=20, choices=Motivo.choices, blank=True
    )

    class Meta(ColegioModel.Meta):
        verbose_name = "clase"
        verbose_name_plural = "clases"
        ordering = ["fecha", "inicio"]
        constraints = [
            models.UniqueConstraint(
                fields=["taller", "fecha", "inicio"], name="clase_unica_por_taller_fecha_hora"
            ),
            models.CheckConstraint(condition=Q(inicio__lt=F("fin")), name="clase_inicio_antes_de_fin"),
            models.CheckConstraint(
                condition=Q(suspendida=True, motivo_suspension__gt="")
                | Q(suspendida=False, motivo_suspension=""),
                name="clase_motivo_solo_si_suspendida",
            ),
        ]

    def __str__(self):
        return f"{self.taller} {self.fecha:%d-%m-%Y} {self.inicio:%H:%M}"

    @property
    def es_futura(self):
        return self.fecha > timezone.localdate()


class Asistencia(ColegioModel):
    class Motivo(models.TextChoices):
        SIN_INFORMAR = "sin_informar", "Sin informar"
        SALUD = "salud", "Salud"
        FAMILIAR = "familiar", "Familiar"
        OTRO = "otro", "Otro"

    clase = models.ForeignKey(Clase, on_delete=models.PROTECT, related_name="asistencias")
    estudiante = models.ForeignKey(Estudiante, on_delete=models.PROTECT, related_name="asistencias")
    presente = models.BooleanField()
    motivo = models.CharField(max_length=20, choices=Motivo.choices, blank=True)
    # Cifrada: aunque el formulario lo advierte, alguien puede escribir algo de salud (plan §3).
    nota = CampoCifrado(null=True, blank=True)
    registrada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta(ColegioModel.Meta):
        verbose_name = "asistencia"
        verbose_name_plural = "asistencias"
        constraints = [
            models.UniqueConstraint(fields=["clase", "estudiante"], name="asistencia_unica_por_clase"),
            models.CheckConstraint(
                condition=Q(presente=False) | Q(motivo="", nota__isnull=True), name="presente_sin_motivo"
            ),
        ]

    def __str__(self):
        return f"Asistencia {self.pk}"
