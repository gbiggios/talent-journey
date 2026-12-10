"""Talleres, horarios e inscripciones (spec 003, US3 y US4; research R4 y R8).

Choque de horario: mismo día e `inicio < otro_fin` y `otro_inicio < fin`
(bloques que solo se tocan no chocan).
Los cambios de horario se serializan por año y las inscripciones por taller (`select_for_update`).
"""

from django.db import IntegrityError, transaction
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.colegios.contexto import requerir_colegio_actual
from talent.colegios.models import Membresia

from ..models import AnioEscolar, BloqueHorario, Estudiante, Inscripcion, Sala, Taller, normalizar_nombre
from . import limites
from .anios import exigir_editable
from .errores import Rechazo
from .estudiantes import buscar

CAMPOS = ("nombre", "objetivo", "cupo", "sala", "docente")


# --- Opciones válidas para formularios --------------------------------------------------------------------


def salas_disponibles(actual=None):
    consulta = Sala.objects.filter(activa=True)
    return (consulta | Sala.objects.filter(pk=actual.pk)).distinct() if actual else consulta


def docentes_disponibles(actual=None):
    """Personas con membresía activa en el colegio activo (un docente es una membresía, spec 003)."""
    consulta = Membresia.objects.vigentes().filter(colegio=requerir_colegio_actual())
    if actual:
        consulta = (consulta | Membresia.objects.filter(pk=actual.pk)).distinct()
    return consulta.select_related("usuario").order_by("usuario__nombre")


# --- Horario ----------------------------------------------------------------------------------------------


def _texto_bloque(dia, inicio, fin):
    return f"{BloqueHorario.Dia(dia).label} de {inicio:%H:%M} a {fin:%H:%M}"


def _superpuestos(anio, dia, inicio, fin):
    return BloqueHorario.objects.filter(
        taller__anio=anio, taller__activo=True, dia=dia, inicio__lt=fin, fin__gt=inicio
    ).select_related("taller", "taller__sala")


def validar_bloque(taller, dia, inicio, fin, sala=None, docente=None, excluir_bloque=None):
    """Lanza Rechazo si el bloque es inválido o choca en sala o docente con otro taller activo del año."""
    sala = sala or taller.sala
    docente = docente or taller.docente
    if inicio >= fin:
        raise Rechazo("La hora de término debe ser posterior a la de inicio.")
    cuando = _texto_bloque(dia, inicio, fin)
    for otro in _superpuestos(taller.anio, dia, inicio, fin).exclude(pk=getattr(excluir_bloque, "pk", None)):
        if otro.taller_id == taller.pk:
            raise Rechazo(f"«{taller}» ya tiene un bloque que se superpone el {cuando}.")
        if otro.taller.sala_id == sala.pk:
            raise Rechazo(f"La sala «{sala}» ya está ocupada el {cuando} por el taller «{otro.taller}».")
        if otro.taller.docente_id == docente.pk:
            raise Rechazo(f"El docente ya dicta «{otro.taller}» el {cuando}.")


def _bloquear_anio(anio):
    AnioEscolar.objects.select_for_update().get(pk=anio.pk)


@transaction.atomic
def agregar_bloque(request, taller, dia, inicio, fin):
    _bloquear_anio(taller.anio)
    exigir_editable(taller.anio)
    validar_bloque(taller, dia, inicio, fin)
    bloque = BloqueHorario.objects.create(taller=taller, dia=dia, inicio=inicio, fin=fin)
    registrar_evento(
        Evento.Accion.HORARIO_AGREGADO, request=request, recurso=taller, detalle={"bloque": str(bloque.pk)}
    )
    return bloque


def quitar_bloque(request, bloque):
    exigir_editable(bloque.taller.anio)
    taller = bloque.taller
    bloque.delete()
    registrar_evento(Evento.Accion.HORARIO_QUITADO, request=request, recurso=taller)


# --- Talleres ---------------------------------------------------------------------------------------------


def _nombre_ocupado(anio, nombre, excluir=None):
    return (
        Taller.objects.filter(anio=anio, nombre_normalizado=normalizar_nombre(nombre))
        .exclude(pk=getattr(excluir, "pk", None))
        .exists()
    )


def _guardar(taller):
    if _nombre_ocupado(taller.anio, taller.nombre, excluir=taller):
        raise Rechazo("Ya existe un taller con ese nombre en este año.")
    try:
        with transaction.atomic():
            taller.save()
    except IntegrityError as error:
        raise Rechazo("Ya existe un taller con ese nombre en este año.") from error


def inscritos_activos(taller):
    return taller.inscripciones.filter(activa=True).count()


@transaction.atomic
def crear_taller(request, anio, datos):
    _bloquear_anio(anio)
    exigir_editable(anio)
    limites.exigir_cupo_talleres(anio)
    taller = Taller(anio=anio, **{c: datos.get(c) for c in CAMPOS})
    _guardar(taller)
    registrar_evento(Evento.Accion.TALLER_CREADO, request=request, recurso=taller)
    return taller


@transaction.atomic
def editar_taller(request, taller, datos):
    _bloquear_anio(taller.anio)
    exigir_editable(taller.anio)
    if datos.get("cupo") and datos["cupo"] < inscritos_activos(taller):
        raise Rechazo(f"El cupo no puede ser menor que los {inscritos_activos(taller)} inscritos activos.")
    if taller.activo and (datos["sala"] != taller.sala or datos["docente"] != taller.docente):
        for bloque in taller.bloques.all():  # con la sala o el docente nuevos, ¿choca algún bloque?
            validar_bloque(
                taller, bloque.dia, bloque.inicio, bloque.fin, datos["sala"], datos["docente"], bloque
            )
    cambiados = [c for c in CAMPOS if getattr(taller, c) != datos.get(c)]
    for campo in CAMPOS:
        setattr(taller, campo, datos.get(campo))
    _guardar(taller)
    registrar_evento(
        Evento.Accion.TALLER_EDITADO, request=request, recurso=taller, detalle={"campos": cambiados}
    )
    return taller


@transaction.atomic
def cambiar_estado_taller(request, taller, activo):
    _bloquear_anio(taller.anio)
    exigir_editable(taller.anio)
    if taller.activo == activo:
        return
    if activo:  # al volver, su horario no puede chocar con lo creado mientras estuvo inactivo
        limites.exigir_cupo_talleres(taller.anio)
        for bloque in taller.bloques.all():
            validar_bloque(taller, bloque.dia, bloque.inicio, bloque.fin, excluir_bloque=bloque)
    taller.activo = activo
    taller.save(update_fields=["activo", "modificado"])
    accion = Evento.Accion.TALLER_REACTIVADO if activo else Evento.Accion.TALLER_DESACTIVADO
    registrar_evento(accion, request=request, recurso=taller)


@transaction.atomic
def copiar_talleres(request, origen, destino):
    """Copia talleres y horarios (sin inscripciones) a un año en preparación (FR-005)."""
    _bloquear_anio(destino)
    if destino.estado != AnioEscolar.Estado.PREPARACION:
        raise Rechazo("Solo se pueden copiar talleres a un año en preparación.")
    copiados, omitidos, bloques_omitidos = [], [], 0
    cupo = limites.cupo_talleres(destino)
    for original in origen.talleres.filter(activo=True).select_related("sala", "docente"):
        if (
            len(copiados) >= cupo
            or _nombre_ocupado(destino, original.nombre)
            or not original.sala.activa
            or not original.docente.activa
        ):
            omitidos.append(original.nombre)
            continue
        copia = Taller.objects.create(
            anio=destino,
            **{c: getattr(original, c) for c in CAMPOS},
        )
        for bloque in original.bloques.all():
            try:
                validar_bloque(copia, bloque.dia, bloque.inicio, bloque.fin)
            except Rechazo:
                bloques_omitidos += 1
                continue
            BloqueHorario.objects.create(taller=copia, dia=bloque.dia, inicio=bloque.inicio, fin=bloque.fin)
        copiados.append(copia.nombre)
    registrar_evento(
        Evento.Accion.TALLERES_COPIADOS,
        request=request,
        recurso=destino,
        detalle={"origen": str(origen.pk), "copiados": len(copiados), "omitidos": len(omitidos)},
    )
    return {"copiados": copiados, "omitidos": omitidos, "bloques_omitidos": bloques_omitidos}


# --- Inscripciones ----------------------------------------------------------------------------------------


def candidatos(taller, texto=""):
    """Hasta 10 estudiantes activos no inscritos (activamente) en el taller."""
    inscritos = taller.inscripciones.filter(activa=True).values("estudiante_id")
    return buscar(texto).exclude(pk__in=inscritos).exclude(bloqueado=True)[:10]


def _choque_estudiante(taller, estudiante):
    for bloque in taller.bloques.all():
        otro = (
            _superpuestos(taller.anio, bloque.dia, bloque.inicio, bloque.fin)
            .exclude(taller=taller)
            .filter(taller__inscripciones__estudiante=estudiante, taller__inscripciones__activa=True)
            .first()
        )
        if otro:
            return otro.taller, _texto_bloque(bloque.dia, bloque.inicio, bloque.fin)
    return None


@transaction.atomic
def inscribir(request, taller, estudiante):
    taller = Taller.objects.select_for_update().select_related("anio").get(pk=taller.pk)  # cupo sin carreras
    exigir_editable(taller.anio)
    if not taller.activo:
        raise Rechazo("El taller está desactivado.")
    if not estudiante.activo:
        raise Rechazo("La persona está desactivada.")
    if estudiante.bloqueado:
        raise Rechazo(f"{estudiante} tiene sus datos bloqueados: no se puede inscribir mientras tanto.")
    existente = Inscripcion.objects.filter(taller=taller, estudiante=estudiante).first()
    if existente and existente.activa:
        raise Rechazo(f"{estudiante} ya está inscrita/o en este taller.")
    if taller.cupo is not None and inscritos_activos(taller) >= taller.cupo:
        raise Rechazo(f"El taller llegó a su cupo de {taller.cupo}.")
    choque = _choque_estudiante(taller, estudiante)
    if choque:
        otro, cuando = choque
        raise Rechazo(f"{estudiante} ya tiene «{otro}» el {cuando}.")
    ahora = timezone.now()
    if existente:
        existente.activa, existente.alta, existente.baja = True, ahora, None
        existente.save(update_fields=["activa", "alta", "baja", "modificado"])
        inscripcion = existente
    else:
        inscripcion = Inscripcion.objects.create(taller=taller, estudiante=estudiante, alta=ahora)
    registrar_evento(Evento.Accion.INSCRIPCION_CREADA, request=request, recurso=inscripcion)
    return inscripcion


def dar_de_baja(request, inscripcion):
    exigir_editable(inscripcion.taller.anio)
    if inscripcion.activa:
        inscripcion.activa, inscripcion.baja = False, timezone.now()
        inscripcion.save(update_fields=["activa", "baja", "modificado"])
        registrar_evento(Evento.Accion.INSCRIPCION_BAJA, request=request, recurso=inscripcion)


def estudiante_desde_id(pk):
    return Estudiante.objects.filter(pk=pk).first()
