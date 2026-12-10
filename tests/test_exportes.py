"""US4 · Exportes seguros y auditados (spec 006, FR-008 a FR-013; A-47)."""

import csv
import io
from datetime import date

import pytest
from django.urls import reverse
from openpyxl import load_workbook

from talent.auditoria.models import Evento
from talent.colegios.models import Membresia
from talent.reportes.exportes import celda, nombre_hoja

from .conftest import DOCENTE, crear_usuario, entrar
from .fabricas import (
    crear_anio,
    crear_bitacora,
    crear_clase,
    crear_estudiante,
    crear_taller,
    inscribir,
    registrar,
)

FORMULA = '=HYPERLINK("http://ejemplo.cl","x")'
LARGO = "Taller de robótica y programación avanzada"  # 42 caracteres

# --- Neutralización y nombres de hoja -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("=1+1", "'=1+1"),
        ("+56 9 1234 5678", "'+56 9 1234 5678"),
        ("-3", "'-3"),
        ("@SUMA(A1)", "'@SUMA(A1)"),
        ("\t=1", "'\t=1"),
        ("\r=1", "'\r=1"),
        ("Martina", "Martina"),
        ("a\x0bb\x00c", "abc"),
        (5, 5),
        (0, 0),
        (None, None),
    ],
)
def test_celda_neutraliza_formulas_y_caracteres_de_control(valor, esperado):
    assert celda(valor) == esperado


@pytest.mark.parametrize(
    ("nombres", "esperados"),
    [
        (["Arte: 5°/6°"], ["Arte- 5°-6°"]),
        (["[Teatro]*?\\"], ["-Teatro----"]),
        ([LARGO], [LARGO[:31]]),
        (["", "''"], ["Taller", "Taller (2)"]),
        (["'Coro'"], ["Coro"]),
        (["History"], ["History (2)"]),
        (["Arte", "ARTE", "arte"], ["Arte", "ARTE (2)", "arte (3)"]),
        ([LARGO, LARGO], [LARGO[:31], LARGO[:27].rstrip() + " (2)"]),
    ],
)
def test_nombre_hoja_valido_y_sin_repetir(nombres, esperados):
    usados = set()
    obtenidos = [nombre_hoja(n, usados) for n in nombres]
    assert obtenidos == esperados
    assert all(len(n) <= 31 for n in obtenidos)


# --- Archivos reales ----------------------------------------------------------------------------------------


@pytest.fixture
def datos(colegio_a):
    """Dos talleres con nombres problemáticos, un docente y un estudiante con fórmulas en el nombre, y datos
    que no deben salir del sistema (RUT, correo, nota y bitácora)."""
    anio = crear_anio(colegio_a, 2025)
    usuario = crear_usuario("formula@ejemplo.cl", "@SUMA(1)", (colegio_a, DOCENTE))
    docente = Membresia.objects.get(usuario=usuario)
    arte = crear_taller(colegio_a, anio=anio, nombre="Arte: 5°/6°", docente=docente)
    largo = crear_taller(colegio_a, anio=anio, nombre=LARGO)
    estudiante = crear_estudiante(
        colegio_a, nombres=FORMULA, apellidos="-Rojas", rut="123456785", correo="secreto@ejemplo.cl"
    )
    inscribir(arte, estudiante)
    clase = crear_clase(arte, fecha=date(2025, 4, 7))
    registrar(clase, estudiante, presente=False, nota="Nota reservada de la ausencia")
    crear_bitacora(clase, texto="Texto reservado de la bitácora")
    return {"arte": arte, "largo": largo, "estudiante": estudiante, "docente": usuario}


PROHIBIDOS = ["123456785", "12.345.678-5", "secreto@ejemplo.cl", "Nota reservada", "Texto reservado"]


def _libro(respuesta):
    return load_workbook(io.BytesIO(respuesta.content))


def _textos(libro):
    return " ".join(str(c.value) for hoja in libro for fila in hoja.iter_rows() for c in fila)


def test_excel_general_con_hojas_validas_y_formulas_neutralizadas(cliente, admin_a, datos):
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("reportes:exportar_general"), {"formato": "xlsx"})
    assert respuesta.status_code == 200
    assert respuesta["Content-Type"].startswith("application/vnd.openxmlformats")
    assert respuesta["Cache-Control"] == "no-store"
    assert respuesta["Content-Disposition"].startswith('attachment; filename="asistencia-2025-03-01-a-')
    libro = _libro(respuesta)
    assert libro.sheetnames == ["Resumen", "Arte- 5°-6°", LARGO[:31], "Acerca de"]
    fila = [c for c in libro["Arte- 5°-6°"][2]]
    assert fila[0].value == "'-Rojas" and fila[1].value == "'" + FORMULA
    assert all(c.data_type != "f" for hoja in libro for f in hoja.iter_rows() for c in f)
    resumen = {f[0].value: f for f in libro["Resumen"].iter_rows(min_row=2)}
    assert resumen["Arte: 5°/6°"][1].value == "'@SUMA(1)"
    assert resumen["Arte: 5°/6°"][8].value == 0  # porcentaje como número
    textos = _textos(libro)
    assert not [p for p in PROHIBIDOS if p in textos]
    assert "no lo compartas fuera del colegio" in textos


def test_csv_para_excel_en_espanol(cliente, admin_a, datos):
    entrar(cliente, admin_a)
    respuesta = cliente.get(
        reverse("reportes:exportar_taller", kwargs={"pk": datos["arte"].pk}), {"formato": "csv"}
    )
    assert respuesta["Content-Type"] == "text/csv; charset=utf-8"
    assert respuesta.content.startswith("﻿".encode())
    filas = list(csv.reader(io.StringIO(respuesta.content.decode("utf-8-sig")), delimiter=";"))
    assert filas[0][:3] == ["Apellidos", "Nombres", "Curso"]
    assert filas[1][:2] == ["'-Rojas", "'" + FORMULA]
    assert not [p for p in PROHIBIDOS if p in respuesta.content.decode("utf-8-sig")]
    assert respuesta["Content-Disposition"] == (
        'attachment; filename="asistencia-arte-56-2025-03-01-a-2025-12-15.csv"'
    )


def test_cada_exporte_queda_auditado_sin_datos_personales(cliente, admin_a, datos):
    entrar(cliente, admin_a)
    cliente.get(reverse("reportes:exportar_general"), {"formato": "xlsx"})
    cliente.get(reverse("reportes:exportar_taller", kwargs={"pk": datos["arte"].pk}), {"formato": "csv"})
    cliente.get(reverse("reportes:exportar_alertas"), {"formato": "csv", "umbral": 60})
    eventos = list(Evento.objects.filter(accion=Evento.Accion.EXPORTE_DESCARGADO).order_by("fecha"))
    assert [(e.detalle["informe"], e.detalle["formato"]) for e in eventos] == [
        ("general", "xlsx"),
        ("taller", "csv"),
        ("alertas", "csv"),
    ]
    assert eventos[0].detalle["filas"] == 3  # 2 talleres + 1 estudiante
    assert eventos[1].recurso_id == str(datos["arte"].pk) and eventos[1].detalle["filas"] == 1
    assert eventos[2].detalle["umbral"] == 60
    assert all(e.actor == admin_a and e.detalle["desde"] == "2025-03-01" for e in eventos)
    assert not [e for e in eventos if "Rojas" in str(e.detalle) or "HYPERLINK" in str(e.detalle)]


def test_formato_desconocido_responde_400_sin_evento(cliente, admin_a, datos):
    entrar(cliente, admin_a)
    for ruta, kwargs in [
        ("reportes:exportar_general", {}),
        ("reportes:exportar_taller", {"pk": datos["arte"].pk}),
        ("reportes:exportar_alertas", {}),
    ]:
        assert cliente.get(reverse(ruta, kwargs=kwargs), {"formato": "pdf"}).status_code == 400
    assert not Evento.objects.filter(accion=Evento.Accion.EXPORTE_DESCARGADO).exists()


def test_el_docente_exporta_solo_lo_suyo(cliente, datos):
    entrar(cliente, datos["docente"])
    ajeno = cliente.get(reverse("reportes:exportar_taller", kwargs={"pk": datos["largo"].pk}))
    assert ajeno.status_code == 404
    general = cliente.get(reverse("reportes:exportar_general"), {"formato": "csv"})
    talleres = [f[0] for f in csv.reader(io.StringIO(general.content.decode("utf-8-sig")), delimiter=";")]
    assert talleres == ["Taller", "Arte: 5°/6°"]


def test_alertas_en_excel(cliente, admin_a, colegio_a):
    taller = crear_taller(colegio_a, anio=crear_anio(colegio_a, 2025), nombre="Orquesta")
    estudiante = crear_estudiante(colegio_a, apellidos="Mitad")
    inscribir(taller, estudiante)
    for dia in range(1, 5):
        registrar(crear_clase(taller, fecha=date(2025, 6, dia)), estudiante, presente=dia % 2 == 0)
    entrar(cliente, admin_a)
    libro = _libro(cliente.get(reverse("reportes:exportar_alertas")))
    assert libro.sheetnames == ["Alertas", "Acerca de"]
    fila = [c.value for c in libro["Alertas"][2]]
    assert fila[0] == "Mitad" and fila[3] == "Orquesta" and fila[7] == 50


def test_exporte_vacio_no_falla(cliente, admin_a, colegio_a):
    crear_anio(colegio_a, 2025)
    entrar(cliente, admin_a)
    libro = _libro(cliente.get(reverse("reportes:exportar_general")))
    assert libro.sheetnames == ["Resumen", "Acerca de"]
    assert libro["Resumen"].max_row == 1
