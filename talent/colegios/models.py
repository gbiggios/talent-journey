import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower
from django.utils import timezone

from .contexto import AccesoEntreColegios, colegio_actual, en_colegio, requerir_colegio_actual


class Colegio(models.Model):
    """Cliente de la plataforma: dueño de todos sus datos."""

    class Estado(models.TextChoices):
        ACTIVO = "activo", "Activo"
        SUSPENDIDO = "suspendido", "Suspendido"
        # Datos eliminados al terminar el contrato; la fila queda: la auditoría la referencia (spec 008).
        ELIMINADO = "eliminado", "Eliminado"

    class Plan(models.TextChoices):
        PILOTO = "piloto", "Piloto"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=150)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.ACTIVO)
    plan = models.CharField(max_length=20, choices=Plan.choices, default=Plan.PILOTO)
    # Se guardan desde ya para no cambiar el modelo cuando llegue el cobro (D15); se aplican en la spec 009.
    limite_estudiantes = models.PositiveIntegerField(default=1000)
    limite_talleres = models.PositiveIntegerField(default=50)
    # Años que se guardan los datos de un año escolar cerrado (plan §7; spec 008, R5).
    retencion_anios = models.PositiveSmallIntegerField(
        "retención (años)", default=2, validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    # Umbral de alerta de baja asistencia de los reportes (spec 009; antes fijo en 75, spec 006).
    umbral_alerta = models.PositiveSmallIntegerField(
        "umbral de alerta (%)", default=75, validators=[MinValueValidator(1), MaxValueValidator(100)]
    )
    # Contrato de encargo aceptado (spec 009, R1); el historial queda en la auditoría.
    contrato_version = models.CharField("versión del contrato aceptada", max_length=20, blank=True)
    contrato_aceptado_en = models.DateTimeField(null=True, blank=True)
    contrato_aceptado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    fecha_alta = models.DateTimeField(auto_now_add=True)
    eliminado_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "colegio"
        verbose_name_plural = "colegios"
        ordering = ["nombre"]
        constraints = [models.UniqueConstraint(Lower("nombre"), name="colegio_nombre_unico")]

    def __str__(self):
        return self.nombre

    @property
    def activo(self):
        return self.estado == self.Estado.ACTIVO


class MembresiaQuerySet(models.QuerySet):
    def vigentes(self):
        """Membresía activa, de un usuario activo, en un colegio activo."""
        return self.filter(activa=True, usuario__is_active=True, colegio__estado=Colegio.Estado.ACTIVO)


class Membresia(models.Model):
    """Pertenencia de un usuario a un colegio, con un rol."""

    class Rol(models.TextChoices):
        ADMIN_COLEGIO = "admin_colegio", "Administrador de colegio"
        DOCENTE = "docente", "Docente"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="membresias")
    colegio = models.ForeignKey(Colegio, on_delete=models.PROTECT, related_name="membresias")
    rol = models.CharField(max_length=20, choices=Rol.choices)
    activa = models.BooleanField(default=True)
    fecha_alta = models.DateTimeField(auto_now_add=True)

    objects = MembresiaQuerySet.as_manager()

    class Meta:
        verbose_name = "membresía"
        verbose_name_plural = "membresías"
        constraints = [
            models.UniqueConstraint(fields=["usuario", "colegio"], name="membresia_unica_por_colegio")
        ]

    def __str__(self):
        return f"{self.usuario} · {self.colegio} ({self.get_rol_display()})"


class AccesoSoporte(models.Model):
    """Acceso temporal y de solo lectura del operador a un colegio (plan §8; spec 009, R2).

    Es un dato de la plataforma sobre el colegio (como `Membresia`), no un dato del colegio.
    """

    MAX_MINUTOS = 60

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    colegio = models.ForeignKey(Colegio, on_delete=models.PROTECT, related_name="accesos_soporte")
    operador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    motivo = models.CharField(max_length=300)
    inicio = models.DateTimeField(default=timezone.now)
    fin = models.DateTimeField()
    cerrado_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "acceso de soporte"
        verbose_name_plural = "accesos de soporte"
        ordering = ["-inicio"]
        constraints = [
            models.CheckConstraint(condition=Q(inicio__lt=F("fin")), name="soporte_inicio_antes_de_fin")
        ]

    def __str__(self):
        return f"Soporte {self.colegio} {self.inicio:%d-%m-%Y %H:%M}"

    @property
    def vigente(self):
        return self.cerrado_en is None and self.fin > timezone.now()


class ColegioManager(models.Manager):
    """Manager por defecto de todo dato de colegio: filtra por el colegio activo y falla si no lo hay."""

    def get_queryset(self):
        return super().get_queryset().filter(colegio=requerir_colegio_actual())


class ColegioModel(models.Model):
    """Base de todo modelo con datos de un colegio (constitución, principio I).

    - `objects` (por defecto) solo ve el colegio activo y falla sin contexto.
    - `sin_aislamiento` ve todos los colegios: uso restringido a módulos de plataforma y auditoría
      (lo verifica tests/test_aislamiento.py).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    colegio = models.ForeignKey(Colegio, on_delete=models.PROTECT, editable=False, related_name="+")
    creado = models.DateTimeField(auto_now_add=True)
    modificado = models.DateTimeField(auto_now=True)

    objects = ColegioManager()
    # ruff confunde este manager con un campo; el manager por defecto lo fija Meta.default_manager_name.
    sin_aislamiento = models.Manager()  # noqa: DJ012

    class Meta:
        abstract = True
        default_manager_name = "objects"

    def save(self, *args, **kwargs):
        actual = requerir_colegio_actual()
        if self.colegio_id is None:
            self.colegio = actual
        elif self.colegio_id != actual.pk:
            raise AccesoEntreColegios("El objeto pertenece a otro colegio.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.colegio_id != requerir_colegio_actual().pk:
            raise AccesoEntreColegios("El objeto pertenece a otro colegio.")
        return super().delete(*args, **kwargs)

    def refresh_from_db(self, *args, **kwargs):
        # Releer un objeto que ya se tiene es leerlo en su propio colegio; con RLS (spec 010), sin colegio
        # activo la base no lo devolvería.
        if colegio_actual() is None and self.colegio_id is not None:
            with en_colegio(Colegio.objects.get(pk=self.colegio_id)):
                return super().refresh_from_db(*args, **kwargs)
        return super().refresh_from_db(*args, **kwargs)


class Invitacion(ColegioModel):
    """Invitación a un colegio (spec 002). El enlace lleva un token secreto: solo se guarda su SHA-256."""

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        ACEPTADA = "aceptada", "Aceptada"
        REVOCADA = "revocada", "Revocada"
        VENCIDA = "vencida", "Vencida"

    email = models.EmailField("correo")
    rol = models.CharField(max_length=20, choices=Membresia.Rol.choices)
    token_hash = models.CharField(max_length=64, unique=True)
    expira = models.DateTimeField()
    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    aceptada_en = models.DateTimeField(null=True, blank=True)
    aceptada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    revocada_en = models.DateTimeField(null=True, blank=True)

    class Meta(ColegioModel.Meta):
        verbose_name = "invitación"
        verbose_name_plural = "invitaciones"
        ordering = ["-creado"]
        constraints = [
            models.UniqueConstraint(
                fields=["colegio", "email"],
                condition=models.Q(aceptada_en__isnull=True, revocada_en__isnull=True),
                name="invitacion_abierta_unica_por_correo",
            )
        ]

    def __str__(self):
        return f"Invitación {self.get_rol_display()} ({self.estado})"

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    @property
    def estado(self):
        if self.aceptada_en:
            return self.Estado.ACEPTADA
        if self.revocada_en:
            return self.Estado.REVOCADA
        if self.expira <= timezone.now():
            return self.Estado.VENCIDA
        return self.Estado.PENDIENTE
