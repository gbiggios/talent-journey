import uuid

from django.conf import settings
from django.db import models


class EventoInmutable(RuntimeError):
    """Los eventos de auditoría no se modifican ni se borran (plan §8)."""


class EventoQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise EventoInmutable("Los eventos de auditoría no se pueden modificar.")

    def delete(self):
        raise EventoInmutable("Los eventos de auditoría no se pueden borrar.")


class Evento(models.Model):
    """Registro inmutable de una acción de seguridad. Nunca guarda datos personales de estudiantes.

    Además de esta protección, un trigger de PostgreSQL rechaza UPDATE y DELETE (migración 0002).
    """

    class Accion(models.TextChoices):
        SESION_INICIADA = "sesion_iniciada", "Sesión iniciada"
        SESION_FALLIDA = "sesion_fallida", "Inicio de sesión fallido"
        SESION_CERRADA = "sesion_cerrada", "Sesión cerrada"
        COLEGIO_ELEGIDO = "colegio_elegido", "Colegio elegido"
        COLEGIO_CAMBIADO = "colegio_cambiado", "Colegio cambiado"
        COLEGIO_ELECCION_DENEGADA = "colegio_eleccion_denegada", "Elección de colegio denegada"
        SALA_CREADA = "sala_creada", "Sala creada"
        SALA_EDITADA = "sala_editada", "Sala editada"
        SALA_DESACTIVADA = "sala_desactivada", "Sala desactivada"
        SALA_REACTIVADA = "sala_reactivada", "Sala reactivada"
        ACCESO_OTRO_COLEGIO_DENEGADO = "acceso_otro_colegio_denegado", "Acceso a otro colegio denegado"
        ACCESO_ROL_DENEGADO = "acceso_rol_denegado", "Acceso denegado por rol"
        PLATAFORMA_COLEGIO_CAMBIADO = "plataforma_colegio_cambiado", "Plataforma: colegio cambiado"
        PLATAFORMA_USUARIO_CAMBIADO = "plataforma_usuario_cambiado", "Plataforma: usuario cambiado"
        PLATAFORMA_MEMBRESIA_CAMBIADA = "plataforma_membresia_cambiada", "Plataforma: membresía cambiada"

    class Resultado(models.TextChoices):
        OK = "ok", "Correcto"
        DENEGADO = "denegado", "Denegado"
        ERROR = "error", "Error"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    accion = models.CharField(max_length=40, choices=Accion.choices, db_index=True)
    recurso_tipo = models.CharField(max_length=50, blank=True)
    recurso_id = models.CharField(max_length=64, blank=True)
    colegio = models.ForeignKey(
        "colegios.Colegio", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    ip = models.GenericIPAddressField(null=True, blank=True)
    resultado = models.CharField(max_length=10, choices=Resultado.choices, default=Resultado.OK)
    detalle = models.JSONField(default=dict, blank=True)

    objects = EventoQuerySet.as_manager()

    class Meta:
        verbose_name = "evento de auditoría"
        verbose_name_plural = "eventos de auditoría"
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.fecha:%Y-%m-%d %H:%M} {self.get_accion_display()}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise EventoInmutable("Los eventos de auditoría no se pueden modificar.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise EventoInmutable("Los eventos de auditoría no se pueden borrar.")
