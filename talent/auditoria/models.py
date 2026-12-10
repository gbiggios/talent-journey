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
        INVITACION_CREADA = "invitacion_creada", "Invitación creada"
        INVITACION_REENVIADA = "invitacion_reenviada", "Invitación reenviada"
        INVITACION_REVOCADA = "invitacion_revocada", "Invitación revocada"
        INVITACION_ACEPTADA = "invitacion_aceptada", "Invitación aceptada"
        INVITACION_INVALIDA = "invitacion_invalida", "Invitación inválida"
        MEMBRESIA_DESACTIVADA = "membresia_desactivada", "Membresía desactivada"
        MEMBRESIA_REACTIVADA = "membresia_reactivada", "Membresía reactivada"
        MFA_ACTIVADO = "mfa_activado", "Verificación en dos pasos activada"
        MFA_DESACTIVADO = "mfa_desactivado", "Verificación en dos pasos desactivada"
        MFA_RESTABLECIDO = "mfa_restablecido", "Verificación en dos pasos restablecida"
        MFA_VERIFICADO = "mfa_verificado", "Segundo paso verificado"
        MFA_FALLIDO = "mfa_fallido", "Código de segundo paso incorrecto"
        CODIGOS_RECUPERACION_GENERADOS = "codigos_recuperacion_generados", "Códigos de recuperación generados"
        CODIGO_RECUPERACION_USADO = "codigo_recuperacion_usado", "Código de recuperación usado"
        CUENTA_BLOQUEADA = "cuenta_bloqueada", "Cuenta bloqueada por intentos"
        CLAVE_RECUPERACION_SOLICITADA = "clave_recuperacion_solicitada", "Recuperación de clave solicitada"
        CLAVE_RESTABLECIDA = "clave_restablecida", "Clave restablecida"
        CLAVE_CAMBIADA = "clave_cambiada", "Clave cambiada"
        SESION_VENCIDA = "sesion_vencida", "Sesión vencida por inactividad"
        ANIO_CREADO = "anio_creado", "Año escolar creado"
        ANIO_ACTIVADO = "anio_activado", "Año escolar activado"
        TALLERES_COPIADOS = "talleres_copiados", "Talleres copiados de otro año"
        ESTUDIANTE_CREADO = "estudiante_creado", "Estudiante creado"
        ESTUDIANTE_EDITADO = "estudiante_editado", "Estudiante editado"
        ESTUDIANTE_DESACTIVADO = "estudiante_desactivado", "Estudiante desactivado"
        ESTUDIANTE_REACTIVADO = "estudiante_reactivado", "Estudiante reactivado"
        TALLER_CREADO = "taller_creado", "Taller creado"
        TALLER_EDITADO = "taller_editado", "Taller editado"
        TALLER_DESACTIVADO = "taller_desactivado", "Taller desactivado"
        TALLER_REACTIVADO = "taller_reactivado", "Taller reactivado"
        HORARIO_AGREGADO = "horario_agregado", "Bloque de horario agregado"
        HORARIO_QUITADO = "horario_quitado", "Bloque de horario quitado"
        INSCRIPCION_CREADA = "inscripcion_creada", "Inscripción creada"
        INSCRIPCION_BAJA = "inscripcion_baja", "Inscripción dada de baja"
        PERIODO_SIN_CLASES_CREADO = "periodo_sin_clases_creado", "Período sin clases creado"
        PERIODO_SIN_CLASES_QUITADO = "periodo_sin_clases_quitado", "Período sin clases quitado"
        CLASES_GENERADAS = "clases_generadas", "Clases generadas"
        CLASE_CREADA = "clase_creada", "Clase creada"
        CLASE_EDITADA = "clase_editada", "Clase editada"
        CLASE_SUSPENDIDA = "clase_suspendida", "Clase suspendida"
        CLASE_REACTIVADA = "clase_reactivada", "Clase reactivada"
        CLASE_ELIMINADA = "clase_eliminada", "Clase eliminada"
        ASISTENCIA_REGISTRADA = "asistencia_registrada", "Asistencia registrada"
        ASISTENCIA_MODIFICADA = "asistencia_modificada", "Asistencia modificada"
        PLANIFICACION_CREADA = "planificacion_creada", "Planificación creada"
        PLANIFICACION_EDITADA = "planificacion_editada", "Planificación editada"
        PLANIFICACION_ENVIADA = "planificacion_enviada", "Planificación enviada a revisión"
        PLANIFICACION_APROBADA = "planificacion_aprobada", "Planificación aprobada"
        PLANIFICACION_DEVUELTA = "planificacion_devuelta", "Planificación devuelta con observaciones"
        PLANIFICACION_ELIMINADA = "planificacion_eliminada", "Planificación eliminada"
        BITACORA_GUARDADA = "bitacora_guardada", "Bitácora guardada"
        BITACORA_BORRADA = "bitacora_borrada", "Bitácora borrada"
        EXPORTE_DESCARGADO = "exporte_descargado", "Exporte descargado"
        ESTUDIANTES_IMPORTADOS = "estudiantes_importados", "Estudiantes cargados desde Excel"
        IMPORTACION_V1 = "importacion_v1", "Importación desde la v1"
        DATOS_TITULAR_EXPORTADOS = "datos_titular_exportados", "Datos de un titular descargados"
        ESTUDIANTE_BLOQUEADO = "estudiante_bloqueado", "Estudiante bloqueado"
        ESTUDIANTE_DESBLOQUEADO = "estudiante_desbloqueado", "Estudiante desbloqueado"
        ESTUDIANTE_ANONIMIZADO = "estudiante_anonimizado", "Estudiante anonimizado"
        RETENCION_CAMBIADA = "retencion_cambiada", "Retención cambiada"
        RETENCION_APLICADA = "retencion_aplicada", "Retención aplicada"
        EXPORTE_COMPLETO = "exporte_completo", "Exporte completo del colegio"
        COLEGIO_ELIMINADO = "colegio_eliminado", "Datos del colegio eliminados"
        LLAVES_ROTADAS = "llaves_rotadas", "Llaves de cifrado rotadas"
        CONTRATO_ACEPTADO = "contrato_aceptado", "Contrato aceptado"
        SOPORTE_INICIADO = "soporte_iniciado", "Soporte iniciado"
        SOPORTE_TERMINADO = "soporte_terminado", "Soporte terminado"
        SOPORTE_PAGINA = "soporte_pagina", "Soporte: página vista"
        SOPORTE_DENEGADO = "soporte_denegado", "Soporte: acción rechazada"
        CONFIGURACION_CAMBIADA = "configuracion_cambiada", "Configuración del colegio cambiada"
        CLAVE_ENLACE_ENVIADO = "clave_enlace_enviado", "Enlace de restablecimiento de clave enviado"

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
