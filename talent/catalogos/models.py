import hashlib
import hmac

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q

from talent.colegios.contexto import requerir_colegio_actual
from talent.colegios.models import ColegioModel
from talent.core.cifrado import CampoCifrado


def normalizar_nombre(nombre):
    """Clave de unicidad: sin espacios sobrantes y sin distinguir mayúsculas (FR-012)."""
    return " ".join(nombre.split()).casefold()


def _espacios(texto):
    return " ".join((texto or "").split())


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
        self.nombre = _espacios(self.nombre)
        self.nombre_normalizado = normalizar_nombre(self.nombre)
        super().save(*args, **kwargs)


class AnioEscolar(ColegioModel):
    """Año escolar (spec 003): agrupa talleres, inscripciones y, desde la spec 004, clases."""

    class Estado(models.TextChoices):
        PREPARACION = "preparacion", "En preparación"
        ACTIVO = "activo", "Activo"
        CERRADO = "cerrado", "Cerrado"

    anio = models.PositiveSmallIntegerField(
        "año", validators=[MinValueValidator(2000), MaxValueValidator(2100)]
    )
    inicio = models.DateField()
    termino = models.DateField("término")
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PREPARACION)

    class Meta(ColegioModel.Meta):
        verbose_name = "año escolar"
        verbose_name_plural = "años escolares"
        ordering = ["-anio"]
        constraints = [
            models.UniqueConstraint(fields=["colegio", "anio"], name="anio_unico_por_colegio"),
            models.UniqueConstraint(
                fields=["colegio"], condition=Q(estado="activo"), name="un_anio_activo_por_colegio"
            ),
            models.CheckConstraint(condition=Q(inicio__lt=F("termino")), name="anio_inicio_antes_de_termino"),
        ]

    def __str__(self):
        return str(self.anio)

    @property
    def cerrado(self):
        return self.estado == self.Estado.CERRADO


def indice_rut(colegio_id, rut_normalizado):
    """Índice ciego del RUT: HMAC con llave propia y el colegio en la entrada (no se cruza entre colegios)."""
    mensaje = f"{colegio_id}:{rut_normalizado}".encode()
    return hmac.new(settings.INDICE_CIEGO_LLAVE.encode(), mensaje, hashlib.sha256).hexdigest()


class Estudiante(ColegioModel):
    """Estudiante (NNA). Solo los datos indispensables (plan §3); RUT y correo cifrados (plan §7)."""

    class MotivoBloqueo(models.TextChoices):
        SOLICITUD = "solicitud", "Solicitud del titular o su apoderado"
        VERIFICACION = "verificacion", "Datos en verificación"
        OTRO = "otro", "Otro"

    nombres = models.CharField(max_length=80)
    apellidos = models.CharField(max_length=80)
    curso = models.CharField(max_length=30)
    rut = CampoCifrado(null=True, blank=True)
    # NULL (y no "") cuando no hay RUT: el índice único parcial solo aplica a RUT informados.
    rut_indice = models.CharField(max_length=64, null=True, blank=True, editable=False, db_index=True)  # noqa: DJ001
    correo = CampoCifrado("correo institucional", null=True, blank=True)
    activo = models.BooleanField(default=True)
    # Bloqueo: se suspende el tratamiento mientras se resuelve una solicitud (Ley 21.719; spec 008, R3).
    bloqueado = models.BooleanField(default=False)
    bloqueo_motivo = models.CharField(
        "motivo del bloqueo", max_length=20, choices=MotivoBloqueo.choices, blank=True
    )
    bloqueado_en = models.DateTimeField(null=True, blank=True)
    # Supresión por anonimización, irreversible (spec 008, R2).
    anonimizado_en = models.DateTimeField(null=True, blank=True)

    class Meta(ColegioModel.Meta):
        verbose_name = "estudiante"
        verbose_name_plural = "estudiantes"
        ordering = ["apellidos", "nombres"]
        constraints = [
            models.UniqueConstraint(
                fields=["colegio", "rut_indice"],
                condition=Q(rut_indice__isnull=False),
                name="rut_unico_por_colegio",
            ),
            models.CheckConstraint(
                condition=Q(bloqueado=True, bloqueo_motivo__gt="") | Q(bloqueado=False, bloqueo_motivo=""),
                name="estudiante_motivo_solo_si_bloqueado",
            ),
            models.CheckConstraint(
                condition=Q(anonimizado_en__isnull=True)
                | Q(rut__isnull=True, correo__isnull=True, bloqueado=False, activo=False),
                name="estudiante_anonimizado_sin_datos",
            ),
        ]

    def __str__(self):
        return self.nombre_completo

    def save(self, *args, **kwargs):
        self.nombres = _espacios(self.nombres)
        self.apellidos = _espacios(self.apellidos)
        self.curso = _espacios(self.curso)
        self.rut = self.rut or None
        self.correo = (self.correo or "").strip().lower() or None
        colegio_id = self.colegio_id or requerir_colegio_actual().pk
        self.rut_indice = indice_rut(colegio_id, self.rut) if self.rut else None
        super().save(*args, **kwargs)

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}"

    @property
    def anonimizado(self):
        return self.anonimizado_en is not None


class Taller(ColegioModel):
    anio = models.ForeignKey(
        AnioEscolar, on_delete=models.PROTECT, related_name="talleres", verbose_name="año"
    )
    nombre = models.CharField(max_length=100)
    nombre_normalizado = models.CharField(max_length=100, editable=False)
    objetivo = models.TextField("objetivo general", max_length=1000)
    cupo = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1)])
    sala = models.ForeignKey(Sala, on_delete=models.PROTECT, related_name="talleres")
    docente = models.ForeignKey(
        "colegios.Membresia", on_delete=models.PROTECT, related_name="talleres", verbose_name="docente"
    )
    activo = models.BooleanField(default=True)

    class Meta(ColegioModel.Meta):
        verbose_name = "taller"
        verbose_name_plural = "talleres"
        ordering = ["-activo", "nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["colegio", "anio", "nombre_normalizado"], name="taller_nombre_unico_por_anio"
            )
        ]

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        self.nombre = _espacios(self.nombre)
        self.nombre_normalizado = normalizar_nombre(self.nombre)
        super().save(*args, **kwargs)


class BloqueHorario(ColegioModel):
    class Dia(models.IntegerChoices):
        LUNES = 1, "Lunes"
        MARTES = 2, "Martes"
        MIERCOLES = 3, "Miércoles"
        JUEVES = 4, "Jueves"
        VIERNES = 5, "Viernes"
        SABADO = 6, "Sábado"

    taller = models.ForeignKey(Taller, on_delete=models.CASCADE, related_name="bloques")
    dia = models.PositiveSmallIntegerField("día", choices=Dia.choices)
    inicio = models.TimeField()
    fin = models.TimeField()

    class Meta(ColegioModel.Meta):
        verbose_name = "bloque de horario"
        verbose_name_plural = "bloques de horario"
        ordering = ["dia", "inicio"]
        constraints = [
            models.CheckConstraint(condition=Q(inicio__lt=F("fin")), name="bloque_inicio_antes_de_fin")
        ]

    def __str__(self):
        return f"{self.get_dia_display()} {self.inicio:%H:%M}–{self.fin:%H:%M}"


class Inscripcion(ColegioModel):
    estudiante = models.ForeignKey(Estudiante, on_delete=models.PROTECT, related_name="inscripciones")
    taller = models.ForeignKey(Taller, on_delete=models.PROTECT, related_name="inscripciones")
    activa = models.BooleanField(default=True)
    alta = models.DateTimeField()
    baja = models.DateTimeField(null=True, blank=True)

    class Meta(ColegioModel.Meta):
        verbose_name = "inscripción"
        verbose_name_plural = "inscripciones"
        constraints = [
            models.UniqueConstraint(fields=["estudiante", "taller"], name="inscripcion_unica_por_taller")
        ]

    def __str__(self):
        return f"Inscripción {self.pk}"
