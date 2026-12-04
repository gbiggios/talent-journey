import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from talent.core.cifrado import CampoCifrado


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def _crear(self, email, password, **extra):
        if not email:
            raise ValueError("El correo es obligatorio.")
        usuario = self.model(email=self.normalize_email(email).strip().lower(), **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def get_by_natural_key(self, email):
        # El login no distingue mayúsculas ni espacios: el correo se guarda normalizado.
        return self.get(email=email.strip().lower())

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._crear(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra["is_staff"] = True
        extra["is_superuser"] = True
        return self._crear(email, password, **extra)


class Usuario(AbstractBaseUser, PermissionsMixin):
    """Persona que entra a la plataforma. Entra con su correo (nunca con su RUT, A-20).

    El operador de plataforma es el único con is_staff + is_superuser (plan §5).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField("correo", unique=True)
    nombre = models.CharField(max_length=120)
    is_active = models.BooleanField("activo", default=True)
    is_staff = models.BooleanField("acceso al panel de plataforma", default=False)
    fecha_alta = models.DateTimeField(auto_now_add=True)
    # Subirla cierra todas las sesiones de la cuenta (research R10 de la spec 002).
    version_sesion = models.PositiveIntegerField(default=0, editable=False)

    objects = UsuarioManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["nombre"]

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)


class DispositivoTOTP(models.Model):
    """App autenticadora de una cuenta (verificación en dos pasos, plan §5).

    El secreto va cifrado (plan §7).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="totp")
    secreto = CampoCifrado()
    confirmado = models.BooleanField(default=False)
    ultimo_paso = models.BigIntegerField(default=0)  # anti-repetición: paso TOTP del último código aceptado
    fallos = models.PositiveSmallIntegerField(default=0)
    bloqueado_hasta = models.DateTimeField(null=True, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "verificación en dos pasos"
        verbose_name_plural = "verificaciones en dos pasos"

    def __str__(self):
        return f"Verificación en dos pasos de {self.usuario}"


class CodigoRecuperacion(models.Model):
    """Código de un solo uso para entrar sin la app autenticadora. Solo se guarda su HMAC."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="codigos_recuperacion"
    )
    codigo_hash = models.CharField(max_length=64, unique=True)
    usado_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "código de recuperación"
        verbose_name_plural = "códigos de recuperación"

    def __str__(self):
        return f"Código de recuperación de {self.usuario}"
