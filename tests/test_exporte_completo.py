"""US5 · Exporte completo del colegio (spec 008, FR-011)."""

import io
import json
import zipfile
from datetime import date

from django.urls import reverse

from talent.auditoria.models import Evento

from .conftest import CLAVE, entrar
from .fabricas import (
    crear_anio,
    crear_bitacora,
    crear_clase,
    crear_estudiante,
    crear_taller,
    inscribir,
    registrar,
)


def _datos(colegio):
    taller = crear_taller(colegio, anio=crear_anio(colegio, 2025), nombre="Orquesta")
    estudiante = crear_estudiante(colegio, nombres="Martina", rut="12345678-5", correo="m@colegio.cl")
    inscribir(taller, estudiante)
    clase = crear_clase(taller, fecha=date(2025, 4, 7))
    registrar(clase, estudiante, presente=False, nota="Control médico")
    crear_bitacora(clase, texto="Ensayo general")


def test_zip_con_todo_el_colegio_y_nada_de_otro(cliente, admin_a, colegio_a, colegio_b):
    _datos(colegio_a)
    crear_estudiante(colegio_b, nombres="DelColegioB")
    entrar(cliente, admin_a)
    respuesta = cliente.enviar(reverse("privacidad:exporte"), {"clave": CLAVE})
    assert respuesta["Content-Type"] == "application/zip" and respuesta["Cache-Control"] == "no-store"
    assert respuesta["Content-Disposition"].startswith('attachment; filename="datos-colegio-a-')
    archivo = zipfile.ZipFile(io.BytesIO(respuesta.content))
    nombres = set(archivo.namelist())
    assert {
        "LEEME.txt",
        "colegio.json",
        "personas.json",
        "estudiantes.json",
        "asistencias.json",
        "bitacoras.json",
        "auditoria.json",
        "talleres.json",
        "inscripciones.json",
    } <= nombres
    leer = {n: json.loads(archivo.read(n)) for n in nombres if n.endswith(".json")}
    (estudiante,) = leer["estudiantes.json"]
    assert (estudiante["nombres"], estudiante["rut"], estudiante["correo"]) == (
        "Martina",
        "12345678-5",
        "m@colegio.cl",
    )
    assert leer["asistencias.json"][0]["nota"] == "Control médico"
    assert leer["bitacoras.json"][0]["texto"] == "Ensayo general"
    assert "admin.a@ejemplo.cl" in {p["usuario__email"] for p in leer["personas.json"]}
    assert "rut_indice" not in estudiante
    todo = b"".join(archivo.read(n) for n in nombres).decode()
    assert "DelColegioB" not in todo and "Colegio B" not in todo
    evento = Evento.objects.get(accion=Evento.Accion.EXPORTE_COMPLETO)
    assert evento.resultado == Evento.Resultado.OK and evento.detalle["registros"] > 5


def test_clave_incorrecta(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    respuesta = cliente.enviar(reverse("privacidad:exporte"), {"clave": "no-es"}, follow=True)
    assert "La contraseña no es correcta" in respuesta.content.decode()
    assert Evento.objects.get(accion=Evento.Accion.EXPORTE_COMPLETO).resultado == Evento.Resultado.DENEGADO


def test_el_docente_no_exporta(cliente, docente_a):
    entrar(cliente, docente_a)
    assert cliente.enviar(reverse("privacidad:exporte"), {"clave": CLAVE}).status_code == 403
