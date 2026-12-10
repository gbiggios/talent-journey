"""US3 · Importación de una base de la v1 (spec 007, FR-009 a FR-013)."""

import io
import sqlite3
from datetime import date, time

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection

from talent.auditoria.models import Evento
from talent.catalogos.models import AnioEscolar, Estudiante, Taller
from talent.clases.models import Asistencia, Bitacora, Clase, Planificacion
from talent.colegios.contexto import en_colegio, plataforma
from talent.colegios.models import Membresia
from talent.importacion.v1 import bloque_de, motivo_de
from talent.reportes.services import informe_taller, periodo_por_defecto

from .fabricas import crear_anio, crear_estudiante, crear_taller
from .v1_esquema import crear_base_v1

Motivo = Asistencia.Motivo


@pytest.fixture
def base(tmp_path):
    return crear_base_v1(tmp_path / "talent_journey.db")


def importar(ruta, colegio, *extra, anio=2025):
    salida = io.StringIO()
    call_command(
        "importar_v1", str(ruta), "--colegio", str(colegio.pk), "--anio", str(anio), *extra, stdout=salida
    )
    return salida.getvalue()


# --- Prueba y aplicación ----------------------------------------------------------------------------------


def test_la_prueba_no_guarda_nada(base, colegio_a):
    salida = importar(base, colegio_a)
    assert "Prueba: no se guardó nada" in salida and "     3  talleres" in salida
    with en_colegio(colegio_a):
        assert (
            not AnioEscolar.objects.exists()
            and not Taller.objects.exists()
            and not Estudiante.objects.exists()
        )
    assert not get_user_model().objects.filter(email="camila@colegio.cl").exists()
    assert not Evento.objects.filter(accion=Evento.Accion.IMPORTACION_V1).exists()


def test_aplicar_trae_todo_con_las_reglas_de_la_v2(base, colegio_a):
    salida = importar(base, colegio_a, "--aplicar")
    assert "Importación aplicada." in salida
    with en_colegio(colegio_a):
        anio = AnioEscolar.objects.get()
        assert (anio.anio, anio.estado, anio.inicio) == (2025, AnioEscolar.Estado.CERRADO, date(2025, 3, 1))
        talleres = {t.nombre: t for t in Taller.objects.all()}
        assert set(talleres) == {"Orquesta", "Coro", "orquesta (2)"}
        bloque = talleres["Orquesta"].bloques.get()
        assert (bloque.dia, bloque.inicio, bloque.fin) == (1, time(17), time(18))
        assert not talleres["Coro"].bloques.exists()

        orquesta = list(Clase.objects.filter(taller=talleres["Orquesta"]).order_by("fecha"))
        assert [(c.fecha, c.inicio) for c in orquesta] == [
            (date(2025, 4, 7), time(17)),
            (date(2025, 4, 14), time(17)),
        ]
        coro = Clase.objects.get(taller=talleres["Coro"])
        assert (coro.suspendida, coro.motivo_suspension, coro.inicio) == (True, "otro", time(16))

        estudiantes = {e.nombres: e for e in Estudiante.objects.all()}
        martina, tomas = estudiantes["Martina"], estudiantes["Tomás"]
        assert (martina.apellidos, martina.rut, martina.correo) == (
            "Soto Díaz",
            "12345678-5",
            "martina@colegio.cl",
        )
        assert (tomas.rut, tomas.correo) == (None, None)  # RUT y correo inválidos
        assert talleres["Coro"].inscripciones.count() == 1  # la inscripción repetida queda en una

        asistencias = {
            (a.clase.fecha, a.estudiante.nombres): a
            for a in Asistencia.objects.select_related("clase", "estudiante")
        }
        assert len(asistencias) == 6  # la de la clase repetida se omite
        salud = asistencias[(date(2025, 4, 7), "Tomás")]
        assert (salud.motivo, salud.nota) == (Motivo.SALUD, "Certificado médico")
        assert asistencias[(date(2025, 4, 14), "Martina")].motivo == Motivo.FAMILIAR
        assert asistencias[(date(2025, 4, 14), "Tomás")].motivo == Motivo.OTRO
        assert (
            asistencias[(date(2025, 4, 7), "Ana")].motivo,
            asistencias[(date(2025, 4, 7), "Ana")].nota,
        ) == (
            Motivo.SIN_INFORMAR,
            None,
        )

        assert Bitacora.objects.count() == 2
        planes = {(p.taller.nombre, p.mes): p for p in Planificacion.objects.select_related("taller")}
        assert set(planes) == {("Orquesta", 4), ("Coro", 5)}
        assert planes[("Orquesta", 4)].habilidades == "Ritmo"
        assert {p.estado for p in planes.values()} == {Planificacion.Estado.BORRADOR}

        informe = informe_taller(talleres["Orquesta"], periodo_por_defecto(anio))
        assert (informe["registradas"], informe["total"], informe["presentes"]) == (2, 6, 2)

    camila = get_user_model().objects.get(email="camila@colegio.cl")
    assert not camila.has_usable_password()
    assert Membresia.objects.get(usuario=camila, colegio=colegio_a).rol == Membresia.Rol.DOCENTE
    assert "     2  cuentas de docente nuevas (sin clave)" in salida
    assert "     1  bitácoras que nombran a un inscrito (revisarlas)" in salida
    assert "horario «A convenir» no se entiende" in salida
    assert "mes «Primer semestre» que no se entiende" in salida
    assert "Planificación repetida de «Orquesta» en Abril" in salida
    assert "Taller «orquesta» repetido" in salida

    evento = Evento.objects.get(accion=Evento.Accion.IMPORTACION_V1)
    assert evento.colegio == colegio_a and evento.actor is None
    assert (evento.detalle["anio"], evento.detalle["asistencias"], evento.detalle["talleres"]) == (2025, 6, 3)


def test_lo_cifrado_no_queda_en_claro(base, colegio_a):
    importar(base, colegio_a, "--aplicar")
    with plataforma(), connection.cursor() as cursor:  # lectura cruda: RLS la limitaría al colegio activo
        cursor.execute("SELECT texto FROM clases_bitacora")
        bitacoras = " ".join(t for (t,) in cursor.fetchall())
        cursor.execute("SELECT nota FROM clases_asistencia WHERE nota IS NOT NULL")
        notas = " ".join(t for (t,) in cursor.fetchall())
        cursor.execute("SELECT rut FROM catalogos_estudiante WHERE rut IS NOT NULL")
        ruts = " ".join(t for (t,) in cursor.fetchall())
    assert bitacoras and notas and ruts  # que la lectura cruda sí vea filas
    assert "Ensayo general" not in bitacoras and "Certificado" not in notas and "12345678" not in ruts


def test_reutiliza_estudiante_y_docente_existentes(base, colegio_a):
    existente = crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto Díaz", rut="12345678-5")
    usuario = get_user_model().objects.create_user(
        email="camila@colegio.cl", nombre="Camila", password="x" * 20
    )
    salida = importar(base, colegio_a, "--aplicar")
    assert "     1  estudiantes que ya existían (por RUT)" in salida
    with en_colegio(colegio_a):
        assert Estudiante.objects.filter(nombres="Martina").get().pk == existente.pk
        assert Taller.objects.get(nombre="Orquesta").docente.usuario == usuario
    assert usuario.has_usable_password()  # su clave no se toca


def test_no_toca_otros_colegios(base, colegio_a, colegio_b):
    del_b = crear_estudiante(colegio_b, nombres="Martina", apellidos="Soto Díaz", rut="12345678-5")
    importar(base, colegio_a, "--aplicar")
    with en_colegio(colegio_a):
        assert Estudiante.objects.get(nombres="Martina").pk != del_b.pk
    with en_colegio(colegio_b):
        assert Estudiante.objects.count() == 1 and not Taller.objects.exists()


# --- Rechazos ---------------------------------------------------------------------------------------------


def test_rechaza_un_anio_con_talleres(base, colegio_a):
    crear_taller(colegio_a, anio=crear_anio(colegio_a, 2025), nombre="Existente")
    with pytest.raises(CommandError, match="ya tiene talleres"):
        importar(base, colegio_a, "--aplicar")
    with en_colegio(colegio_a):
        assert list(Taller.objects.values_list("nombre", flat=True)) == ["Existente"]


def test_usa_un_anio_existente_vacio(base, colegio_a):
    anio = crear_anio(colegio_a, 2025, estado=AnioEscolar.Estado.PREPARACION)
    importar(base, colegio_a, "--aplicar")
    with en_colegio(colegio_a):
        assert Taller.objects.filter(anio=anio).count() == 3


def test_rechaza_lo_que_no_es_una_base_v1(tmp_path, colegio_a):
    otra = tmp_path / "otra.db"
    sqlite3.connect(otra).execute("CREATE TABLE cosas (id INTEGER)").connection.close()
    texto = tmp_path / "texto.db"
    texto.write_text("no es una base", encoding="utf-8")
    for ruta, mensaje in [
        (otra, "No es una base de la v1"),
        (texto, "no es una base de datos SQLite"),
        (tmp_path / "no-existe.db", "No existe el archivo"),
    ]:
        with pytest.raises(CommandError, match=mensaje):
            importar(ruta, colegio_a)


def test_rechaza_docente_sin_correo_valido(tmp_path, colegio_a):
    ruta = crear_base_v1(
        tmp_path / "v1.db",
        docente=[(1, "11111111-1", "Camila", "Rojas", "Soto", "9", "sin-correo", "x", 1)],
        taller=[(1, "Orquesta", "Lunes 17:00-18:00", 1, 1, "x")],
    )
    with pytest.raises(CommandError, match="no tiene un correo válido"):
        importar(ruta, colegio_a, "--aplicar")


def test_rechaza_colegio_inexistente_y_fechas_malas(base, colegio_a):
    with pytest.raises(CommandError, match="No existe el colegio"):
        call_command("importar_v1", str(base), "--colegio", "Colegio Fantasma", "--anio", "2025")
    with pytest.raises(CommandError, match="anterior a su término"):
        importar(base, colegio_a, "--inicio", "2025-12-01", "--termino", "2025-03-01")


# --- Traducciones -----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("horario", "esperado"),
    [
        ("Lunes 17:00-18:00", (1, time(17), time(18))),
        ("Miércoles 19:30 - 20:30", (3, time(19, 30), time(20, 30))),
        ("SÁBADO 9:00-10:30", (6, time(9), time(10, 30))),
        ("Domingo 10:00-11:00", None),
        ("Lunes 18:00-17:00", None),
        ("Lunes 25:00-26:00", None),
        ("A convenir", None),
        ("", None),
    ],
)
def test_bloque_de(horario, esperado):
    assert bloque_de(horario) == esperado


@pytest.mark.parametrize(
    ("justificacion", "motivo"),
    [
        ("Certificado médico", Motivo.SALUD),
        ("enfermo", Motivo.SALUD),
        ("Hora al dentista (control)", Motivo.SALUD),
        ("Viaje familiar", Motivo.FAMILIAR),
        ("Funeral de un abuelo", Motivo.FAMILIAR),
        ("Se quedó dormido", Motivo.OTRO),
        ("", Motivo.SIN_INFORMAR),
        (None, Motivo.SIN_INFORMAR),
    ],
)
def test_motivo_de(justificacion, motivo):
    assert motivo_de(justificacion) == motivo
