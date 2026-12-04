"""Lista declarativa de la matriz de aislamiento (research R6 de la spec 001).

Toda ruta con un identificador `<uuid:...>` DEBE estar aquí con sus métodos. Si se agrega una ruta nueva y
no se lista, `test_toda_ruta_con_uuid_esta_en_la_matriz` falla.
Cada entrada: nombre de la ruta → (fábrica que crea el objeto en un colegio, métodos).
"""

from datetime import timedelta

from django.utils import timezone

from talent.colegios.contexto import en_colegio
from talent.colegios.models import Invitacion, Membresia

from .conftest import crear_sala, crear_usuario
from .fabricas import crear_anio, crear_estudiante, inscribir, taller_completo


def _invitacion(colegio):
    creador = crear_usuario("creador.matriz@ejemplo.cl")
    with en_colegio(colegio):
        return Invitacion.objects.create(
            email="invitada.matriz@ejemplo.cl",
            rol=Membresia.Rol.DOCENTE,
            token_hash="0" * 64,
            expira=timezone.now() + timedelta(hours=72),
            creada_por=creador,
        )


def _membresia(colegio):
    usuario = crear_usuario("miembro.matriz@ejemplo.cl")
    return Membresia.objects.create(usuario=usuario, colegio=colegio, rol=Membresia.Rol.DOCENTE)


def _bloque(colegio):
    taller = taller_completo(colegio)
    with en_colegio(colegio):
        return taller.bloques.get()


RUTAS_CON_ID = {
    "salas:editar": (lambda c: crear_sala(c, "Gimnasio"), ["GET", "POST"]),
    "salas:desactivar": (lambda c: crear_sala(c, "Gimnasio"), ["POST"]),
    "salas:reactivar": (lambda c: crear_sala(c, "Gimnasio"), ["POST"]),
    "personas:revocar_invitacion": (_invitacion, ["POST"]),
    "personas:reenviar_invitacion": (_invitacion, ["POST"]),
    "personas:desactivar_membresia": (_membresia, ["POST"]),
    "personas:reactivar_membresia": (_membresia, ["POST"]),
    # Spec 003
    "anios:activar": (lambda c: crear_anio(c, 2027, "preparacion"), ["POST"]),
    "anios:copiar": (lambda c: crear_anio(c, 2027, "preparacion"), ["POST"]),
    "estudiantes:detalle": (crear_estudiante, ["GET"]),
    "estudiantes:editar": (crear_estudiante, ["GET", "POST"]),
    "estudiantes:desactivar": (crear_estudiante, ["POST"]),
    "estudiantes:reactivar": (crear_estudiante, ["POST"]),
    "talleres:detalle": (taller_completo, ["GET"]),
    "talleres:editar": (taller_completo, ["GET", "POST"]),
    "talleres:desactivar": (taller_completo, ["POST"]),
    "talleres:reactivar": (taller_completo, ["POST"]),
    "talleres:agregar_bloque": (taller_completo, ["POST"]),
    "talleres:quitar_bloque": (lambda c: _bloque(c), ["POST"]),
    "talleres:candidatos": (taller_completo, ["GET"]),
    "talleres:inscribir": (taller_completo, ["POST"]),
    "talleres:baja_inscripcion": (lambda c: inscribir(taller_completo(c), crear_estudiante(c)), ["POST"]),
    "mis_talleres:detalle": (taller_completo, ["GET"]),
}

# Apps cuyos modelos son datos de un colegio: todos deben heredar ColegioModel.
APPS_DE_COLEGIO = ["catalogos"]
# Modelos de colegio en apps mixtas (`colegios` también tiene Colegio y Membresia, que por diseño
# no lo heredan).
MODELOS_DE_COLEGIO_SUELTOS = [Invitacion]
