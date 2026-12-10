"""Datos de demostración 100 % sintéticos (FR-027, plan §2.7). Nunca usar con personas reales.

Crea dos colegios ficticios, un administrador y un docente en cada uno, un monitor con membresía en ambos,
algunas salas y, por colegio, el año 2026 activo con talleres, horarios y estudiantes inscritos (spec 003),
sus feriados y vacaciones, las clases del año y la asistencia de las clases pasadas (spec 004), y
planificaciones en distintos estados y bitácoras de ejemplo (spec 005), y dos estudiantes con baja
asistencia para que las alertas tengan contenido (spec 006).
Los correos usan el dominio reservado ejemplo.cl. Los estudiantes no llevan RUT ni correo: un RUT
"inventado" podría ser el de una persona real.
"""

import os
import secrets
from datetime import date, datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import AnioEscolar, BloqueHorario, Estudiante, Inscripcion, Sala, Taller
from talent.clases.models import Asistencia, Bitacora, Clase, PeriodoSinClases, Planificacion
from talent.clases.services.asistencia import nomina
from talent.clases.services.clases import dias_sin_clases, generar_en_rango
from talent.colegios.contexto import en_colegio
from talent.colegios.contrato import CONTRATO_VERSION
from talent.colegios.models import Colegio, Membresia
from talent.reportes.services import alertas, periodo_por_defecto

ADMIN = Membresia.Rol.ADMIN_COLEGIO
DOCENTE = Membresia.Rol.DOCENTE

COLEGIOS = {
    "Colegio Los Aromos": ["Gimnasio", "Sala de Música", "Laboratorio"],
    "Colegio Altamira": ["Gimnasio", "Biblioteca"],
}
USUARIOS = [
    ("admin.aromos@ejemplo.cl", "Carolina Fuentes", [("Colegio Los Aromos", ADMIN)]),
    ("docente.aromos@ejemplo.cl", "Rodrigo Vera", [("Colegio Los Aromos", DOCENTE)]),
    ("admin.altamira@ejemplo.cl", "Paula Ibáñez", [("Colegio Altamira", ADMIN)]),
    ("docente.altamira@ejemplo.cl", "Tomás Reyes", [("Colegio Altamira", DOCENTE)]),
    ("monitor@ejemplo.cl", "Andrea Molina", [("Colegio Los Aromos", DOCENTE), ("Colegio Altamira", DOCENTE)]),
]

LUN, MAR, MIE, JUE, VIE = 1, 2, 3, 4, 5
# colegio → [(taller, objetivo, sala, correo del docente, cupo, [(día, inicio, fin)])]
TALLERES = {
    "Colegio Los Aromos": [
        (
            "Orquesta",
            "Tocar repertorio en conjunto y presentarse a fin de semestre.",
            "Sala de Música",
            "docente.aromos@ejemplo.cl",
            20,
            [(LUN, "16:00", "17:30"), (MIE, "16:00", "17:30")],
        ),
        (
            "Básquetbol",
            "Desarrollar técnica y juego en equipo.",
            "Gimnasio",
            "monitor@ejemplo.cl",
            15,
            [(MAR, "16:00", "17:30"), (JUE, "16:00", "17:30")],
        ),
        (
            "Robótica",
            "Diseñar y programar robots simples.",
            "Laboratorio",
            "docente.aromos@ejemplo.cl",
            12,
            [(VIE, "15:00", "16:30")],
        ),
    ],
    "Colegio Altamira": [
        (
            "Ajedrez",
            "Aprender aperturas y pensamiento estratégico.",
            "Biblioteca",
            "docente.altamira@ejemplo.cl",
            None,
            [(MAR, "16:00", "17:00")],
        ),
        (
            "Fútbol",
            "Mejorar condición física y juego colectivo.",
            "Gimnasio",
            "monitor@ejemplo.cl",
            18,
            [(LUN, "16:00", "17:30"), (MIE, "16:00", "17:30")],
        ),
    ],
}
NOMBRES = [
    "Martina",
    "Tomás",
    "Florencia",
    "Benjamín",
    "Josefa",
    "Vicente",
    "Emilia",
    "Agustín",
    "Isidora",
    "Maximiliano",
    "Antonella",
    "Joaquín",
]
APELLIDOS = ["Soto", "Muñoz", "Rojas", "Díaz", "Pérez", "Contreras", "Silva", "Morales", "Araya", "Espinoza"]
CURSOS = ["5°A", "5°B", "6°A", "7°B"]
ESTUDIANTES_POR_COLEGIO = {"Colegio Los Aromos": 24, "Colegio Altamira": 12}
PERIODOS_SIN_CLASES = [
    (date(2026, 5, 21), date(2026, 5, 21), "Feriado Glorias Navales"),
    (date(2026, 6, 22), date(2026, 7, 3), "Vacaciones de invierno"),
    (date(2026, 9, 17), date(2026, 9, 19), "Fiestas Patrias"),
]
MOTIVOS = [
    Asistencia.Motivo.SALUD,
    Asistencia.Motivo.FAMILIAR,
    Asistencia.Motivo.SIN_INFORMAR,
    Asistencia.Motivo.OTRO,
]
BITACORAS = [
    "Calentamiento y repaso de lo trabajado la semana anterior.",
    "Trabajo en grupos pequeños; el grupo avanzó bien en la parte central.",
    "Práctica guiada y cierre con una muestra breve entre compañeros.",
    "Se repasaron las reglas de seguridad del espacio antes de empezar.",
]
ACTIVIDADES = "Semana 1: repaso. Semanas 2 y 3: práctica guiada. Semana 4: muestra."
# (taller, se marca ausente una de cada N asistencias presentes del primer inscrito)
BAJA_ASISTENCIA = [("Orquesta", 2), ("Básquetbol", 3)]
DIAS_SIN_REGISTRAR = 7  # la última semana queda pendiente, para que el docente demo tenga dónde pasar lista


class Command(BaseCommand):
    help = "Crea colegios, usuarios y salas de demostración (solo datos sintéticos)."

    @transaction.atomic
    def handle(self, *args, **options):
        Usuario = get_user_model()
        if Usuario.objects.filter(email=USUARIOS[0][0]).exists():
            self.stdout.write("Los usuarios de demostración ya existen.")
            self._contrato()
            self._catalogos()
            self._clases()
            self._planificaciones()
            self._baja_asistencia()
            return

        clave = os.environ.get("DEMO_PASSWORD") or secrets.token_urlsafe(12)
        colegios = {}
        for nombre, salas in COLEGIOS.items():
            colegio = Colegio.objects.create(nombre=nombre)
            colegios[nombre] = colegio
            with en_colegio(colegio):
                for sala in salas:
                    Sala.objects.create(nombre=sala)

        for email, nombre, membresias in USUARIOS:
            usuario = Usuario.objects.create_user(email=email, nombre=nombre, password=clave)
            for colegio, rol in membresias:
                Membresia.objects.create(usuario=usuario, colegio=colegios[colegio], rol=rol)

        self._contrato()
        self._catalogos()
        self._clases()
        self._planificaciones()
        self._baja_asistencia()
        self.stdout.write(self.style.SUCCESS("Datos de demostración creados."))
        for email, _, _ in USUARIOS:
            self.stdout.write(f"  {email}")
        self.stdout.write(f"Contraseña de todos: {clave}")

    def _catalogos(self):
        """Año 2026, talleres, estudiantes e inscripciones, solo en colegios demo que aún no tienen años."""
        for nombre, talleres in TALLERES.items():
            colegio = Colegio.objects.filter(nombre=nombre).first()
            if colegio is None:
                continue
            with en_colegio(colegio):
                if AnioEscolar.objects.exists():
                    continue
                anio = AnioEscolar.objects.create(
                    anio=2026,
                    inicio=date(2026, 3, 2),
                    termino=date(2026, 12, 11),
                    estado=AnioEscolar.Estado.ACTIVO,
                )
                salas = {s.nombre: s for s in Sala.objects.all()}
                docentes = {m.usuario.email: m for m in Membresia.objects.filter(colegio=colegio)}
                creados = []
                for taller_nombre, objetivo, sala, docente, cupo, bloques in talleres:
                    taller = Taller.objects.create(
                        anio=anio,
                        nombre=taller_nombre,
                        objetivo=objetivo,
                        cupo=cupo,
                        sala=salas[sala],
                        docente=docentes[docente],
                    )
                    for dia, inicio, fin in bloques:
                        BloqueHorario.objects.create(
                            taller=taller,
                            dia=dia,
                            inicio=time.fromisoformat(inicio),
                            fin=time.fromisoformat(fin),
                        )
                    creados.append(taller)
                ahora = timezone.now()
                for i in range(ESTUDIANTES_POR_COLEGIO[nombre]):
                    estudiante = Estudiante.objects.create(
                        nombres=NOMBRES[i % len(NOMBRES)],
                        apellidos=f"{APELLIDOS[i % 10]} {APELLIDOS[(i * 3 + 1) % 10]}",
                        curso=CURSOS[i % len(CURSOS)],
                    )
                    # Ningún taller demo comparte día con otro, así que no hay choques de horario.
                    for taller in creados[i % len(creados) :: 2]:
                        if taller.cupo is None or taller.inscripciones.count() < taller.cupo:
                            Inscripcion.objects.create(taller=taller, estudiante=estudiante, alta=ahora)
            self.stdout.write(f"  {nombre}: año 2026, {len(talleres)} talleres y estudiantes de ejemplo.")

    def _clases(self):
        """Feriados, clases y asistencia pasada, solo en colegios demo que aún no tienen clases."""
        for nombre in TALLERES:
            colegio = Colegio.objects.filter(nombre=nombre).first()
            if colegio is None:
                continue
            with en_colegio(colegio):
                anio = AnioEscolar.objects.filter(anio=2026).first()
                if anio is None or Clase.objects.exists():
                    continue
                # La demo de la spec 003 inscribió "hoy": el alta pasa al inicio del año para que haya nómina.
                inicio = timezone.make_aware(datetime.combine(anio.inicio, time(9, 0)))
                Inscripcion.objects.filter(taller__anio=anio, alta__gt=inicio).update(alta=inicio)
                for desde, hasta, descripcion in PERIODOS_SIN_CLASES:
                    PeriodoSinClases.objects.create(
                        anio=anio, desde=desde, hasta=hasta, descripcion=descripcion
                    )
                sin_clases = dias_sin_clases(anio, anio.inicio, anio.termino)
                for taller in anio.talleres.filter(activo=True):
                    generar_en_rango(taller, anio.inicio, anio.termino, sin_clases)
                limite = timezone.localdate() - timedelta(days=DIAS_SIN_REGISTRAR)
                filas = []
                for i, clase in enumerate(
                    Clase.objects.filter(fecha__lte=limite).select_related("taller__docente")
                ):
                    for j, estudiante in enumerate(nomina(clase)):
                        falta = (i * 7 + j * 3) % 9 == 0  # ~11 % de inasistencia, siempre igual
                        filas.append(
                            Asistencia(
                                colegio=colegio,
                                clase=clase,
                                estudiante=estudiante,
                                presente=not falta,
                                motivo=MOTIVOS[(i + j) % len(MOTIVOS)] if falta else "",
                                registrada_por=clase.taller.docente.usuario,
                            )
                        )
                Asistencia.objects.bulk_create(filas)
                total = Clase.objects.count()
            self.stdout.write(
                f"  {nombre}: {total} clases y {len(filas)} registros de asistencia de ejemplo."
            )

    def _planificaciones(self):
        """Planificaciones en todos los estados y bitácoras, solo en colegios demo que aún no tienen."""
        Estado = Planificacion.Estado
        for nombre in TALLERES:
            colegio = Colegio.objects.filter(nombre=nombre).first()
            if colegio is None:
                continue
            with en_colegio(colegio):
                anio = AnioEscolar.objects.filter(anio=2026).first()
                if anio is None or Planificacion.objects.exists():
                    continue
                revisora = Membresia.objects.filter(colegio=colegio, rol=ADMIN).first().usuario
                planes = []
                for i, taller in enumerate(anio.talleres.filter(activo=True).order_by("nombre")):
                    for mes in range(anio.inicio.month, anio.termino.month + 1):
                        if mes <= 10:
                            estado = Estado.APROBADA
                        elif mes == 11:
                            estado = Estado.OBSERVADA if i == 0 else Estado.ENVIADA
                        else:
                            estado = Estado.BORRADOR
                        revisada = estado in (Estado.APROBADA, Estado.OBSERVADA)
                        planes.append(
                            Planificacion(
                                colegio=colegio,
                                taller=taller,
                                mes=mes,
                                habilidades=f"Técnica básica y trabajo en equipo en {taller.nombre.lower()}.",
                                recursos="Materiales de la sala y guía del docente.",
                                actividades=ACTIVIDADES,
                                estado=estado,
                                observacion="Detallar los recursos de la muestra de fin de año."
                                if i == 0 and mes == 11
                                else "",
                                revisada_por=revisora if revisada else None,
                                revisada_en=timezone.now() if revisada else None,
                            )
                        )
                Planificacion.objects.bulk_create(planes)
                con_asistencia = (
                    Clase.objects.filter(asistencias__isnull=False).distinct().select_related("taller")
                )
                bitacoras = [
                    Bitacora(
                        colegio=colegio,
                        clase=clase,
                        texto=BITACORAS[i % len(BITACORAS)],
                        escrita_por=clase.taller.docente.usuario,
                    )
                    for i, clase in enumerate(con_asistencia.select_related("taller__docente__usuario"))
                    if i % 3 == 0
                ]
                Bitacora.objects.bulk_create(bitacoras)
            self.stdout.write(
                f"  {nombre}: {len(planes)} planificaciones y {len(bitacoras)} bitácoras de ejemplo."
            )

    def _baja_asistencia(self):
        """Dos estudiantes de Los Aromos bajo el 75 %, solo si nadie del colegio está en alerta."""
        colegio = Colegio.objects.filter(nombre="Colegio Los Aromos").first()
        if colegio is None:
            return
        with en_colegio(colegio):
            anio = AnioEscolar.objects.filter(anio=2026).first()
            if anio is None:
                return
            talleres = {t.nombre: t for t in anio.talleres.all()}
            if alertas(talleres.values(), periodo_por_defecto(anio)):
                return
            cambios = 0
            for nombre, cada in BAJA_ASISTENCIA:
                inscripcion = (
                    Inscripcion.objects.filter(taller=talleres.get(nombre), activa=True)
                    .order_by("estudiante__apellidos", "estudiante__nombres")
                    .first()
                )
                if inscripcion is None:
                    continue
                presentes = Asistencia.objects.filter(
                    clase__taller=inscripcion.taller, estudiante=inscripcion.estudiante, presente=True
                ).order_by("clase__fecha")
                for i, asistencia in enumerate(presentes):
                    if i % cada == 0:
                        asistencia.presente = False
                        asistencia.motivo = (
                            Asistencia.Motivo.SALUD if i % 4 == 0 else Asistencia.Motivo.SIN_INFORMAR
                        )
                        asistencia.save()
                        cambios += 1
            self.stdout.write(f"  Colegio Los Aromos: {cambios} inasistencias para las alertas de ejemplo.")

    def _contrato(self):
        """Los colegios demo aceptan el contrato vigente con su administradora (spec 009)."""
        for nombre in COLEGIOS:
            colegio = Colegio.objects.filter(nombre=nombre).first()
            admin = Membresia.objects.filter(colegio=colegio, rol=ADMIN).select_related("usuario").first()
            if colegio is None or admin is None or colegio.contrato_version == CONTRATO_VERSION:
                continue
            colegio.contrato_version = CONTRATO_VERSION
            colegio.contrato_aceptado_en = timezone.now()
            colegio.contrato_aceptado_por = admin.usuario
            colegio.save(update_fields=["contrato_version", "contrato_aceptado_en", "contrato_aceptado_por"])
            registrar_evento(
                Evento.Accion.CONTRATO_ACEPTADO,
                actor=admin.usuario,
                colegio=colegio,
                detalle={"version": CONTRATO_VERSION, "datos_demo": True},
            )
            self.stdout.write(f"  {nombre}: contrato {CONTRATO_VERSION} aceptado.")
