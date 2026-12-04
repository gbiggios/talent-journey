from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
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


MESES = [
    (1, "Enero"),
    (2, "Febrero"),
    (3, "Marzo"),
    (4, "Abril"),
    (5, "Mayo"),
    (6, "Junio"),
    (7, "Julio"),
    (8, "Agosto"),
    (9, "Septiembre"),
    (10, "Octubre"),
    (11, "Noviembre"),
    (12, "Diciembre"),
]
LARGO_TEXTO = 2000
LARGO_OBSERVACION = 1000


class Planificacion(ColegioModel):
    """Plan mensual de un taller. Un solo catálogo de estados: el de la revisión (spec 005, research R2)."""

    class Estado(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        ENVIADA = "enviada", "Enviada a revisión"
        OBSERVADA = "observada", "Con observaciones"
        APROBADA = "aprobada", "Aprobada"

    taller = models.ForeignKey(Taller, on_delete=models.PROTECT, related_name="planificaciones")
    mes = models.PositiveSmallIntegerField(
        choices=MESES, validators=[MinValueValidator(1), MaxValueValidator(12)]
    )
    habilidades = models.TextField(max_length=LARGO_TEXTO, blank=True)
    recursos = models.TextField(max_length=LARGO_TEXTO, blank=True)
    actividades = models.TextField(max_length=LARGO_TEXTO, blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.BORRADOR)
    observacion = models.TextField("observación", max_length=LARGO_OBSERVACION, blank=True)
    revisada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    revisada_en = models.DateTimeField(null=True, blank=True)

    class Meta(ColegioModel.Meta):
        verbose_name = "planificación"
        verbose_name_plural = "planificaciones"
        ordering = ["mes"]
        constraints = [
            models.UniqueConstraint(fields=["taller", "mes"], name="planificacion_unica_por_taller_mes"),
            models.CheckConstraint(condition=Q(mes__gte=1, mes__lte=12), name="planificacion_mes_valido"),
        ]

    def __str__(self):
        return f"{self.taller} · {self.get_mes_display()}"

    @property
    def editable(self):
        return self.estado in (self.Estado.BORRADOR, self.Estado.OBSERVADA)


class Bitacora(ColegioModel):
    """Lo que pasó en una clase. Texto libre sobre una clase con niños: va cifrado (research R5)."""

    clase = models.OneToOneField(Clase, on_delete=models.PROTECT, related_name="bitacora")
    texto = CampoCifrado()
    escrita_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta(ColegioModel.Meta):
        verbose_name = "bitácora"
        verbose_name_plural = "bitácoras"

    def __str__(self):
        return f"Bitácora {self.pk}"
