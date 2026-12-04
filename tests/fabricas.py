"""Fábricas de datos de dominio para las pruebas (solo datos sintéticos, FR-027)."""

from datetime import date, datetime, time, timedelta

from django.utils import timezone

from talent.catalogos.models import AnioEscolar, BloqueHorario, Estudiante, Inscripcion, Sala, Taller
from talent.clases.models import Asistencia, Bitacora, Clase, PeriodoSinClases, Planificacion
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia

from .conftest import DOCENTE, crear_usuario

_contador = {"n": 0}


def _n():
    _contador["n"] += 1
    return _contador["n"]


def crear_anio(colegio, anio=2026, estado=AnioEscolar.Estado.ACTIVO, inicio=None, termino=None):
    with en_colegio(colegio):
        return AnioEscolar.objects.create(
            anio=anio,
            inicio=inicio or date(anio, 3, 1),
            termino=termino or date(anio, 12, 15),
            estado=estado,
        )


def crear_estudiante(colegio, nombres=None, apellidos="Prueba", curso="5°B", rut=None, correo=None):
    with en_colegio(colegio):
        return Estudiante.objects.create(
            nombres=nombres or f"Estudiante{_n()}", apellidos=apellidos, curso=curso, rut=rut, correo=correo
        )


def docente_de(colegio):
    usuario = crear_usuario(f"docente{_n()}@ejemplo.cl", "Docente Fábrica", (colegio, DOCENTE))
    return Membresia.objects.get(usuario=usuario, colegio=colegio)


def crear_taller(colegio, anio=None, nombre=None, sala=None, docente=None, cupo=None, bloques=()):
    """`bloques`: tuplas (día, "HH:MM", "HH:MM")."""
    with en_colegio(colegio):
        anio = anio or AnioEscolar.objects.filter(estado=AnioEscolar.Estado.ACTIVO).first()
        sala = sala or Sala.objects.create(nombre=f"Sala {_n()}")
        taller = Taller.objects.create(
            anio=anio,
            nombre=nombre or f"Taller {_n()}",
            objetivo="Objetivo de prueba",
            cupo=cupo,
            sala=sala,
            docente=docente or docente_de(colegio),
        )
        for dia, inicio, fin in bloques:
            BloqueHorario.objects.create(
                taller=taller, dia=dia, inicio=time.fromisoformat(inicio), fin=time.fromisoformat(fin)
            )
        return taller


def inscribir(taller, estudiante, alta=None):
    """`alta`: fecha de inscripción (por defecto, el inicio del año del taller)."""
    alta = alta or taller.anio.inicio
    momento = timezone.make_aware(datetime.combine(alta, time(9, 0)))
    with en_colegio(taller.colegio):
        return Inscripcion.objects.create(taller=taller, estudiante=estudiante, alta=momento)


def taller_completo(colegio):
    """Año activo + taller con un bloque (para la matriz)."""
    with en_colegio(colegio):
        anio = AnioEscolar.objects.filter(estado=AnioEscolar.Estado.ACTIVO).first()
    anio = anio or crear_anio(colegio)
    return crear_taller(colegio, anio=anio, bloques=[(1, "16:00", "17:00")])


# --- Spec 004 ---------------------------------------------------------------------------------------------


def hoy():
    return timezone.localdate()


def crear_anio_en_curso(colegio, estado=AnioEscolar.Estado.ACTIVO):
    """Año que contiene hoy: "pasado" y "futuro" no dependen del día en que corren las pruebas."""
    return crear_anio(
        colegio,
        anio=hoy().year,
        estado=estado,
        inicio=hoy() - timedelta(days=120),
        termino=hoy() + timedelta(days=120),
    )


def crear_clase(taller, fecha=None, inicio="16:00", fin="17:00", suspendida=False):
    with en_colegio(taller.colegio):
        return Clase.objects.create(
            taller=taller,
            fecha=fecha or hoy(),
            inicio=time.fromisoformat(inicio),
            fin=time.fromisoformat(fin),
            suspendida=suspendida,
            motivo_suspension=Clase.Motivo.OTRO if suspendida else "",
        )


def registrar(clase, estudiante, presente=True, motivo="", nota=None, por=None):
    with en_colegio(clase.colegio):
        por = por or clase.taller.docente.usuario
        return Asistencia.objects.create(
            clase=clase,
            estudiante=estudiante,
            presente=presente,
            motivo="" if presente else (motivo or Asistencia.Motivo.SIN_INFORMAR),
            nota=nota,
            registrada_por=por,
        )


def crear_periodo(anio, desde, hasta=None, descripcion="Feriado"):
    with en_colegio(anio.colegio):
        return PeriodoSinClases.objects.create(
            anio=anio, desde=desde, hasta=hasta or desde, descripcion=descripcion
        )


def clase_completa(colegio):
    """Taller con horario y una clase en una fecha pasada del año (para la matriz)."""
    taller = taller_completo(colegio)
    return crear_clase(taller, fecha=taller.anio.inicio + timedelta(days=1))


# --- Spec 005 ---------------------------------------------------------------------------------------------

TEXTOS = {
    "habilidades": "Ritmo y lectura",
    "recursos": "Instrumentos de la sala",
    "actividades": "Ensayos semanales",
}


def crear_planificacion(taller, mes=4, estado=Planificacion.Estado.BORRADOR, **campos):
    with en_colegio(taller.colegio):
        return Planificacion.objects.create(taller=taller, mes=mes, estado=estado, **{**TEXTOS, **campos})


def planificacion_completa(colegio):
    return crear_planificacion(taller_completo(colegio))


def crear_bitacora(clase, texto="Ensayo de la primera parte"):
    with en_colegio(clase.colegio):
        return Bitacora.objects.create(clase=clase, texto=texto, escrita_por=clase.taller.docente.usuario)
