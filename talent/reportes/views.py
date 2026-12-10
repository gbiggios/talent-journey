"""Reportes de asistencia y sus exportes (spec 006)."""

import uuid
from urllib.parse import urlencode

from django import forms
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import render
from django.urls import path

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.catalogos.models import AnioEscolar, Taller
from talent.catalogos.services import anios as servicio_anios
from talent.clases.acceso import admin_o_responsable, es_admin
from talent.clases.calendario import FECHA
from talent.clases.models import MESES
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol

from . import exportes
from . import services as servicio


class PeriodoForm(forms.Form):
    mes = forms.TypedChoiceField(coerce=int, required=False, empty_value=None, choices=())
    desde = forms.DateField(required=False, widget=FECHA)
    hasta = forms.DateField(required=False, widget=FECHA)

    def __init__(self, *args, anio, **kwargs):
        super().__init__(*args, **kwargs)
        self.anio = anio
        meses = (
            range(anio.inicio.month, anio.termino.month + 1) if anio.inicio.year == anio.termino.year else ()
        )
        self.fields["mes"].choices = [("", "Elegir mes…")] + [(m, MESES[m - 1][1]) for m in meses]

    def clean(self):
        datos = super().clean()
        defecto = servicio.periodo_por_defecto(self.anio)
        try:
            if datos.get("mes"):
                datos["periodo"] = servicio.periodo_del_mes(self.anio, datos["mes"])
            else:
                datos["periodo"] = servicio.periodo_entre(
                    self.anio, datos.get("desde") or defecto.desde, datos.get("hasta") or defecto.hasta
                )
        except servicio.PeriodoInvalido as error:
            raise forms.ValidationError(str(error)) from error
        return datos


def _consulta(request, anio):
    """Período y umbral pedidos; si el período no es válido, el error y el período por defecto (R3)."""
    form = PeriodoForm(request.GET, anio=anio)
    periodo = form.cleaned_data["periodo"] if form.is_valid() else servicio.periodo_por_defecto(anio)
    umbral = servicio.umbral_de(request.GET.get("umbral"), request.colegio.umbral_alerta)
    parametros = {"desde": periodo.desde.isoformat(), "hasta": periodo.hasta.isoformat(), "umbral": umbral}
    return {
        "form": form,
        "errores": [e for errores in form.errors.values() for e in errores],
        "periodo": periodo,
        "umbral": umbral,
        "parametros": urlencode(parametros),
    }


def _anio(request):
    """El año en vista; `?anio=<uuid>` lo cambia (como en la grilla de planificaciones)."""
    elegido = request.GET.get("anio", "")
    try:
        anio = AnioEscolar.objects.filter(pk=uuid.UUID(elegido)).first() if elegido else None
    except ValueError:
        anio = None
    if anio:
        servicio_anios.fijar_anio_en_vista(request, anio)
    return servicio_anios.anio_en_vista(request)


def _formato(request):
    formato = request.GET.get("formato", "xlsx")
    return formato if formato in exportes.FORMATOS else None


def _auditar(request, recurso, informe, formato, periodo, filas, **extra):
    # Sin nombres, cursos ni porcentajes de estudiantes (FR-012).
    registrar_evento(
        Evento.Accion.EXPORTE_DESCARGADO,
        request=request,
        recurso=recurso,
        detalle={
            "informe": informe,
            "formato": formato,
            "desde": periodo.desde.isoformat(),
            "hasta": periodo.hasta.isoformat(),
            "filas": filas,
            **extra,
        },
    )


# --- Filas de los exportes --------------------------------------------------------------------------------

ENCABEZADOS_ESTUDIANTE = [
    "Apellidos",
    "Nombres",
    "Curso",
    "Presentes",
    "Ausencias justificadas",
    "Ausencias sin justificar",
    "Clases registradas",
    "Asistencia (%)",
    "Inscripción",
    "Bajo el umbral",
]


def _fila_estudiante(f):
    return [
        f["apellidos"],
        f["nombres"],
        f["curso"],
        f["presentes"],
        f["justificadas"],
        f["sin_justificar"],
        f["total"],
        f["porcentaje"],
        "Baja" if f["baja"] else "Activa",
        "Sí" if f["alerta"] else "",
    ]


def _hoja_taller(taller, informe):
    return exportes.Hoja(
        taller.nombre, ENCABEZADOS_ESTUDIANTE, [_fila_estudiante(f) for f in informe["filas"]]
    )


def _hoja_resumen(resumen):
    encabezados = [
        "Taller",
        "Docente",
        "Estado",
        "Clases con asistencia",
        "Pendientes de registrar",
        "Suspendidas",
        "Presentes",
        "Asistencias registradas",
        "Asistencia (%)",
        "Estudiantes bajo el umbral",
    ]
    filas = [
        [
            t["taller"].nombre,
            t["taller"].docente.usuario.nombre,
            "Activo" if t["taller"].activo else "Inactivo",
            t["registradas"],
            t["pendientes"],
            t["suspendidas"],
            t["presentes"],
            t["total"],
            t["porcentaje"],
            t["en_alerta"],
        ]
        for t in resumen["talleres"]
    ]
    return exportes.Hoja("Resumen", encabezados, filas)


# --- Informe general --------------------------------------------------------------------------------------


@requiere_rol()
def general(request):
    anio = _anio(request)
    contexto = {"anio": anio, "anios": AnioEscolar.objects.all(), "es_admin": es_admin(request)}
    if anio:
        consulta = _consulta(request, anio)
        talleres = servicio.talleres_visibles(request, anio)
        contexto.update(
            consulta, **servicio.resumen_general(talleres, consulta["periodo"], consulta["umbral"])
        )
    return render(request, "reportes/general.html", contexto)


@requiere_rol()
def exportar_general(request):
    formato = _formato(request)
    if formato is None:
        return HttpResponseBadRequest("Formato no disponible.")
    anio = servicio_anios.anio_en_vista(request)
    if anio is None:
        raise Http404
    consulta = _consulta(request, anio)
    periodo, umbral = consulta["periodo"], consulta["umbral"]
    resumen = servicio.resumen_general(servicio.talleres_visibles(request, anio), periodo, umbral)
    hoja = _hoja_resumen(resumen)
    if formato == "csv":
        contenido, filas = exportes.texto_csv(hoja), len(hoja.filas)
    else:
        por_taller = [_hoja_taller(t["taller"], t) for t in resumen["talleres"]]
        contenido = exportes.libro_xlsx(
            [hoja, *por_taller], exportes.acerca_de(request, "Asistencia por taller", periodo, umbral)
        )
        filas = len(hoja.filas) + sum(len(h.filas) for h in por_taller)
    _auditar(request, anio, "general", formato, periodo, filas)
    nombre = exportes.nombre_archivo("asistencia", periodo.desde, "a", periodo.hasta)
    return exportes.descarga(contenido, formato, nombre)


# --- Informe de un taller ---------------------------------------------------------------------------------


@requiere_rol()
def taller(request, pk):
    taller_ = obtener_del_colegio_o_404(request, Taller, pk)
    admin_o_responsable(request, taller_)
    consulta = _consulta(request, taller_.anio)
    return render(
        request,
        "reportes/taller.html",
        {
            "taller": taller_,
            "es_admin": es_admin(request),
            **consulta,
            **servicio.informe_taller(taller_, consulta["periodo"], consulta["umbral"]),
        },
    )


@requiere_rol()
def exportar_taller(request, pk):
    taller_ = obtener_del_colegio_o_404(request, Taller, pk)
    admin_o_responsable(request, taller_)
    formato = _formato(request)
    if formato is None:
        return HttpResponseBadRequest("Formato no disponible.")
    consulta = _consulta(request, taller_.anio)
    periodo, umbral = consulta["periodo"], consulta["umbral"]
    hoja = _hoja_taller(taller_, servicio.informe_taller(taller_, periodo, umbral))
    if formato == "csv":
        contenido = exportes.texto_csv(hoja)
    else:
        contenido = exportes.libro_xlsx(
            [hoja], exportes.acerca_de(request, f"Asistencia de {taller_.nombre}", periodo, umbral)
        )
    _auditar(request, taller_, "taller", formato, periodo, len(hoja.filas))
    nombre = exportes.nombre_archivo("asistencia", taller_.nombre, periodo.desde, "a", periodo.hasta)
    return exportes.descarga(contenido, formato, nombre)


# --- Alertas ----------------------------------------------------------------------------------------------


@requiere_rol()
def alertas(request):
    anio = _anio(request)
    contexto = {"anio": anio, "anios": AnioEscolar.objects.all(), "es_admin": es_admin(request)}
    if anio:
        consulta = _consulta(request, anio)
        talleres = servicio.talleres_visibles(request, anio)
        contexto.update(
            consulta,
            alertas=servicio.alertas(talleres, consulta["periodo"], consulta["umbral"]),
            minimo=servicio.MIN_CLASES,
        )
    return render(request, "reportes/alertas.html", contexto)


@requiere_rol()
def exportar_alertas(request):
    formato = _formato(request)
    if formato is None:
        return HttpResponseBadRequest("Formato no disponible.")
    anio = servicio_anios.anio_en_vista(request)
    if anio is None:
        raise Http404
    consulta = _consulta(request, anio)
    periodo, umbral = consulta["periodo"], consulta["umbral"]
    lista = servicio.alertas(servicio.talleres_visibles(request, anio), periodo, umbral)
    hoja = exportes.Hoja(
        "Alertas",
        [
            "Apellidos",
            "Nombres",
            "Curso",
            "Taller",
            "Docente",
            "Presentes",
            "Clases registradas",
            "Asistencia (%)",
            "Ausencias sin justificar",
        ],
        [
            [
                f["apellidos"],
                f["nombres"],
                f["curso"],
                f["taller"].nombre,
                f["taller"].docente.usuario.nombre,
                f["presentes"],
                f["total"],
                f["porcentaje"],
                f["sin_justificar"],
            ]
            for f in lista
        ],
    )
    if formato == "csv":
        contenido = exportes.texto_csv(hoja)
    else:
        contenido = exportes.libro_xlsx(
            [hoja], exportes.acerca_de(request, "Alertas de baja asistencia", periodo, umbral)
        )
    _auditar(request, anio, "alertas", formato, periodo, len(hoja.filas), umbral=umbral)
    nombre = exportes.nombre_archivo("alertas asistencia", periodo.desde, "a", periodo.hasta)
    return exportes.descarga(contenido, formato, nombre)


app_name = "reportes"
urlpatterns = [
    path("", general, name="general"),
    path("exportar/", exportar_general, name="exportar_general"),
    path("taller/<uuid:pk>/", taller, name="taller"),
    path("taller/<uuid:pk>/exportar/", exportar_taller, name="exportar_taller"),
    path("alertas/", alertas, name="alertas"),
    path("alertas/exportar/", exportar_alertas, name="exportar_alertas"),
]
