"""Estudiantes (spec 003, US2). RUT y correo cifrados; unicidad y búsqueda por índice ciego (research R1)."""

from django.db import IntegrityError, transaction
from django.db.models import Q

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.colegios.contexto import requerir_colegio_actual
from talent.core import rut as rut_util

from ..models import Estudiante, indice_rut
from . import limites

CAMPOS = ("nombres", "apellidos", "curso", "rut", "correo")


class RutDuplicado(Exception):
    pass


def buscar(texto="", curso="", estado="activos"):
    """Por nombre (cada palabra en nombres o apellidos) o por RUT completo (índice ciego)."""
    consulta = Estudiante.objects.all()
    if estado == "activos":
        consulta = consulta.filter(activo=True)
    elif estado == "inactivos":
        consulta = consulta.filter(activo=False)
    if curso:
        consulta = consulta.filter(curso__iexact=curso.strip())
    texto = (texto or "").strip()
    if texto and rut_util.es_valido(texto):
        return consulta.filter(
            rut_indice=indice_rut(requerir_colegio_actual().pk, rut_util.normalizar(texto))
        )
    for palabra in texto.split():
        consulta = consulta.filter(Q(nombres__icontains=palabra) | Q(apellidos__icontains=palabra))
    return consulta


def cursos():
    return list(Estudiante.objects.order_by("curso").values_list("curso", flat=True).distinct())


def _rut_ocupado(rut, excluir=None):
    if not rut:
        return False
    indice = indice_rut(requerir_colegio_actual().pk, rut)
    return Estudiante.objects.filter(rut_indice=indice).exclude(pk=getattr(excluir, "pk", None)).exists()


def _guardar(estudiante):
    if _rut_ocupado(estudiante.rut, excluir=estudiante):
        raise RutDuplicado
    try:
        with transaction.atomic():
            estudiante.save()
    except IntegrityError as error:  # carrera entre dos altas con el mismo RUT
        raise RutDuplicado from error


def crear(request, datos):
    limites.exigir_cupo_estudiantes()
    estudiante = Estudiante(**{campo: datos.get(campo) for campo in CAMPOS})
    _guardar(estudiante)
    registrar_evento(Evento.Accion.ESTUDIANTE_CREADO, request=request, recurso=estudiante)
    return estudiante


def editar(request, estudiante, datos):
    cambiados = [c for c in CAMPOS if (getattr(estudiante, c) or None) != (datos.get(c) or None)]
    for campo in CAMPOS:
        setattr(estudiante, campo, datos.get(campo))
    _guardar(estudiante)
    # Solo los nombres de los campos cambiados: nunca sus valores (plan §8).
    registrar_evento(
        Evento.Accion.ESTUDIANTE_EDITADO, request=request, recurso=estudiante, detalle={"campos": cambiados}
    )
    return estudiante


def cambiar_estado(request, estudiante, activo):
    if estudiante.activo != activo:
        if activo:
            limites.exigir_cupo_estudiantes()
        estudiante.activo = activo
        estudiante.save(update_fields=["activo", "modificado"])
        accion = Evento.Accion.ESTUDIANTE_REACTIVADO if activo else Evento.Accion.ESTUDIANTE_DESACTIVADO
        registrar_evento(accion, request=request, recurso=estudiante)
