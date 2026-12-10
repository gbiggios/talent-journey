"""US1 y US2 · Carga de estudiantes desde Excel (spec 007, FR-001 a FR-008; A-13, F-04)."""

import io
import zipfile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from openpyxl import Workbook, load_workbook

from talent.auditoria.models import Evento
from talent.catalogos.models import Estudiante
from talent.catalogos.services import carga
from talent.colegios.contexto import en_colegio
from talent.core.rut import _digito_verificador

from .conftest import ADMIN, crear_usuario, entrar
from .fabricas import crear_estudiante

ENCABEZADOS = carga.ENCABEZADOS_PLANTILLA


def rut(cuerpo):
    return f"{cuerpo}-{_digito_verificador(str(cuerpo))}"


def planilla(*filas, encabezados=ENCABEZADOS):
    libro = Workbook()
    hoja = libro.active
    hoja.append(encabezados)
    for fila in filas:
        hoja.append(list(fila))
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def subir(cliente, contenido, nombre="estudiantes.xlsx"):
    return cliente.enviar(reverse("carga:revisar"), {"archivo": SimpleUploadedFile(nombre, contenido)})


def confirmar(cliente, respuesta, **extra):
    return cliente.enviar(reverse("carga:confirmar"), {"token": respuesta.context["token"]}, **extra)


def _estudiantes(colegio):
    with en_colegio(colegio):
        return {(e.nombres, e.apellidos): e for e in Estudiante.objects.all()}


@pytest.fixture
def admin(cliente, admin_a):
    return entrar(cliente, admin_a)


# --- Plantilla (US2) --------------------------------------------------------------------------------------


def test_plantilla_con_columnas_e_instrucciones_sin_datos(admin):
    respuesta = admin.get(reverse("carga:plantilla"))
    assert respuesta["Content-Disposition"] == 'attachment; filename="plantilla-estudiantes.xlsx"'
    libro = load_workbook(io.BytesIO(respuesta.content))
    assert libro.sheetnames == ["Estudiantes", "Instrucciones"]
    assert [c.value for c in libro["Estudiantes"][1]] == ENCABEZADOS
    assert libro["Estudiantes"].max_row == 1


def test_la_plantilla_llena_se_carga_sin_tocar_nada(admin, colegio_a):
    vacia = load_workbook(io.BytesIO(admin.get(reverse("carga:plantilla")).content))
    vacia["Estudiantes"].append(["Martina", "Soto Díaz", "5°B", "", ""])
    salida = io.BytesIO()
    vacia.save(salida)
    assert subir(admin, salida.getvalue()).context["resultado"]["crear"] == 1


# --- Revisar y confirmar (US1) ----------------------------------------------------------------------------


def test_revisa_sin_guardar_y_confirma_las_filas_validas(admin, colegio_a, admin_a):
    contenido = planilla(
        ["Martina", "Soto Díaz", "5°B", rut(21111111), "msoto@colegio.cl"],
        ["Tomás", "Muñoz Rojas", "6°A", "", ""],
        ["Josefa", "Pérez Silva", "7°B", "12.345.678-5", ""],
        ["Vicente", "Araya Díaz", "5°A", "12.345.678-9", ""],  # dígito verificador incorrecto
        ["Emilia", "Rojas Morales", "", "", ""],  # sin curso
    )
    respuesta = subir(admin, contenido)
    resultado = respuesta.context["resultado"]
    assert (resultado["crear"], resultado["omitir"]) == (3, 2)
    motivos = {f.fila: f.motivo for f in resultado["filas"] if f.accion == "omitir"}
    assert motivos == {5: "El dígito verificador del RUT no es correcto.", 6: "Falta curso."}
    assert _estudiantes(colegio_a) == {}  # revisar no guarda nada

    respuesta = confirmar(admin, respuesta, follow=True)
    assert "3 creados, 0 actualizados, 0 sin cambios y 2 omitidos" in respuesta.content.decode()
    creados = _estudiantes(colegio_a)
    assert set(creados) == {("Martina", "Soto Díaz"), ("Tomás", "Muñoz Rojas"), ("Josefa", "Pérez Silva")}
    assert creados[("Josefa", "Pérez Silva")].rut == "12345678-5"
    assert creados[("Martina", "Soto Díaz")].correo == "msoto@colegio.cl"

    evento = Evento.objects.get(accion=Evento.Accion.ESTUDIANTES_IMPORTADOS)
    assert evento.actor == admin_a
    assert {k: evento.detalle[k] for k in ("filas", "creados", "omitidos")} == {
        "filas": 5,
        "creados": 3,
        "omitidos": 2,
    }
    assert len(evento.detalle["creados_ids"]) == 3
    assert not [p for p in ("Martina", "Soto", "12345678", "msoto") if p in str(evento.detalle)]


def test_actualiza_por_rut_y_reactiva(admin, colegio_a):
    existente = crear_estudiante(
        colegio_a, nombres="Josefa", apellidos="Pérez Silva", curso="5°B", rut="12345678-5"
    )
    with en_colegio(colegio_a):
        Estudiante.objects.filter(pk=existente.pk).update(activo=False)
    respuesta = subir(admin, planilla(["Josefa", "Pérez Silva", "6°A", "12.345.678-5", ""]))
    (fila,) = respuesta.context["resultado"]["filas"]
    assert (fila.accion, fila.cambios) == ("actualizar", ["curso", "activo"])
    confirmar(admin, respuesta)
    with en_colegio(colegio_a):
        actualizado = Estudiante.objects.get()
    assert (actualizado.pk, actualizado.curso, actualizado.activo) == (existente.pk, "6°A", True)


def test_sin_cambios_y_el_correo_vacio_no_borra(admin, colegio_a):
    crear_estudiante(
        colegio_a, nombres="Ana", apellidos="Soto", curso="5°B", rut="12345678-5", correo="ana@colegio.cl"
    )
    (fila,) = subir(admin, planilla(["Ana", "Soto", "5°B", "12345678-5", ""])).context["resultado"]["filas"]
    assert fila.accion == "sin_cambios"


def test_sin_rut_y_nombre_existente_se_omite(admin, colegio_a):
    crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto Díaz")
    (fila,) = subir(admin, planilla(["martina", "SOTO DIAZ", "5°B", "", ""])).context["resultado"]["filas"]
    assert fila.accion == "omitir" and "agrega el RUT" in fila.motivo


def test_con_rut_se_agrega_al_existente_que_no_tenia(admin, colegio_a):
    existente = crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto Díaz", curso="5°B")
    respuesta = subir(admin, planilla(["Martina", "Soto Díaz", "5°B", "12345678-5", ""]))
    (fila,) = respuesta.context["resultado"]["filas"]
    assert (fila.accion, fila.cambios) == ("actualizar", ["rut"])
    confirmar(admin, respuesta)
    with en_colegio(colegio_a):
        assert Estudiante.objects.get().pk == existente.pk and Estudiante.objects.get().rut == "12345678-5"


def test_repetidas_dentro_del_archivo(admin):
    filas = subir(
        admin,
        planilla(
            ["Ana", "Soto", "5°B", "12345678-5", ""],
            ["Ana María", "Soto", "5°B", "12.345.678-5", ""],
            ["Luis", "Rojas", "6°A", "", ""],
            ["Luis", "Rojas", "6°A", "", ""],
        ),
    ).context["resultado"]["filas"]
    assert [f.accion for f in filas] == ["crear", "omitir", "crear", "omitir"]
    assert filas[1].motivo == "El RUT se repite en la fila 2."
    assert filas[3].motivo.startswith("Se repite en la fila 4")


def test_rut_sin_guion_largos_y_correo(admin):
    filas = subir(
        admin,
        planilla(["Ana", "Soto", "5°B", 12345678, ""], ["B" * 81, "Rojas", "5°B", "", "no-es-correo"]),
    ).context["resultado"]["filas"]
    assert filas[0].motivo == "El RUT debe llevar guion y dígito verificador (12345678-5)."
    assert filas[1].motivo == "Nombres supera 80 caracteres; el correo no es válido."


def test_columnas_de_la_planilla_v1_y_columnas_extra(admin, colegio_a):
    encabezados = [
        "rut_estudiante",
        "nombre",
        "apellido_paterno",
        "apellido_materno",
        "curso",
        "correo_institucional",
        "Observación",
    ]
    respuesta = subir(
        admin,
        planilla(
            ["12.345.678-5", "Ana", "Soto", "Díaz", "5°B", "Ana@Colegio.cl", "x"], encabezados=encabezados
        ),
    )
    assert respuesta.context["resultado"]["ignoradas"] == ["Observación"]
    confirmar(admin, respuesta)
    with en_colegio(colegio_a):
        estudiante = Estudiante.objects.get()
    assert (estudiante.apellidos, estudiante.correo, estudiante.rut) == (
        "Soto Díaz",
        "ana@colegio.cl",
        "12345678-5",
    )


def test_falta_una_columna_obligatoria(admin, colegio_a):
    respuesta = subir(admin, planilla(["Ana", "Soto"], encabezados=["Nombres", "Apellidos"]))
    assert "Faltan columnas obligatorias: Curso." in respuesta.content.decode()
    assert "token" not in respuesta.context


def test_formula_sin_valor_calculado_cuenta_como_vacia(admin):
    (fila,) = subir(admin, planilla(["Ana", "Soto", '="5°B"', "", ""])).context["resultado"]["filas"]
    assert fila.accion == "omitir" and fila.motivo == "Falta curso."


# --- Archivos que se rechazan -----------------------------------------------------------------------------


def _con_entrada(contenido, nombre, datos):
    salida = io.BytesIO()
    with (
        zipfile.ZipFile(io.BytesIO(contenido)) as origen,
        zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as destino,
    ):
        for entrada in origen.infolist():
            destino.writestr(entrada, origen.read(entrada.filename))
        destino.writestr(nombre, datos)
    return salida.getvalue()


@pytest.mark.parametrize(
    ("nombre", "contenido", "mensaje"),
    [
        ("lista.xls", b"\xd0\xcf\x11\xe0", "Solo se aceptan archivos .xlsx"),
        ("lista.xlsm", planilla(), "Solo se aceptan archivos .xlsx"),
        ("lista.csv", b"Nombres;Apellidos;Curso\r\nAna;Soto;5B", "Solo se aceptan archivos .xlsx"),
        ("lista.xlsx", b"Nombres;Apellidos;Curso", "no es un Excel válido"),
        ("lista.xlsx", _con_entrada(planilla(), "otra/cosa.txt", b"x")[:300], "no es un Excel válido"),
        ("lista.xlsx", _con_entrada(planilla(), "xl/vbaProject.bin", b"macro"), "tiene macros"),
        (
            "lista.xlsx",
            _con_entrada(planilla(), "xl/media/relleno.bin", bytes(31 * 1024 * 1024)),
            "demasiado grande",
        ),
        ("lista.xlsx", planilla(), "no tiene filas de estudiantes"),
        ("lista.xlsx", planilla(*[["Ana", f"Soto {i}", "5°B"] for i in range(2001)]), "más de 2.000 filas"),
        ("LISTA.XLSX", planilla(["Ana", "Soto", "5°B"]), None),
    ],
)
def test_archivos_que_se_rechazan_sin_error_del_servidor(admin, nombre, contenido, mensaje):
    respuesta = subir(admin, contenido, nombre)
    assert respuesta.status_code == 200
    if mensaje:
        assert mensaje in respuesta.content.decode() and "token" not in respuesta.context
    else:
        assert respuesta.context["resultado"]["crear"] == 1


def test_archivo_sobre_el_limite(admin, settings):
    settings.SUBIDA_MAX_BYTES = 1000
    respuesta = subir(admin, planilla(["Ana", "Soto", "5°B"]))
    assert "El archivo supera los 2 MB." in respuesta.content.decode()


def test_ningun_archivo_pasa_por_el_disco(admin, settings, monkeypatch):
    """Aunque supere el límite de memoria de Django (2,5 MB), nunca se usa un temporal en disco (FR-007)."""
    settings.FILE_UPLOAD_MAX_MEMORY_SIZE = 10
    from django.core.files import uploadedfile

    def prohibido(*args, **kwargs):
        raise AssertionError("se intentó escribir la subida en disco")

    monkeypatch.setattr(uploadedfile.TemporaryUploadedFile, "__init__", prohibido)
    assert subir(admin, planilla(["Ana", "Soto", "5°B"])).context["resultado"]["crear"] == 1


# --- Confirmación -----------------------------------------------------------------------------------------


def _alterado(token):
    medio = len(token) // 2
    return token[:medio] + ("A" if token[medio] != "A" else "B") + token[medio + 1 :]


def test_token_alterado_vencido_o_ajeno(cliente, otro_cliente, admin_a, admin_b, colegio_a, monkeypatch):
    entrar(cliente, admin_a)
    token = subir(cliente, planilla(["Ana", "Soto", "5°B"])).context["token"]
    otra_admin = crear_usuario("otra.admin@ejemplo.cl", "Otra", (colegio_a, ADMIN))
    casos = [
        (cliente, _alterado(token)),
        (entrar(otro_cliente, otra_admin), token),  # otra persona del mismo colegio
    ]
    for c, t in casos:
        respuesta = c.enviar(reverse("carga:confirmar"), {"token": t}, follow=True)
        assert "La revisión venció o no es válida" in respuesta.content.decode()
    entrar(otro_cliente, admin_b)  # otro colegio
    assert (
        "venció"
        in otro_cliente.enviar(reverse("carga:confirmar"), {"token": token}, follow=True).content.decode()
    )
    monkeypatch.setattr(carga, "VIGENCIA", -1)
    assert (
        "venció" in cliente.enviar(reverse("carga:confirmar"), {"token": token}, follow=True).content.decode()
    )
    assert _estudiantes(colegio_a) == {}
    assert not Evento.objects.filter(accion=Evento.Accion.ESTUDIANTES_IMPORTADOS).exists()


def test_si_otro_registra_el_rut_entretanto_no_se_duplica(admin, colegio_a):
    respuesta = subir(admin, planilla(["Ana", "Soto", "6°A", "12345678-5", ""]))
    crear_estudiante(colegio_a, nombres="Ana", apellidos="Soto", curso="5°B", rut="12345678-5")
    confirmar(admin, respuesta)
    with en_colegio(colegio_a):
        assert Estudiante.objects.count() == 1 and Estudiante.objects.get().curso == "6°A"


def test_el_docente_no_carga(cliente, docente_a):
    entrar(cliente, docente_a)
    assert cliente.get(reverse("carga:inicio")).status_code == 403
    assert cliente.get(reverse("carga:plantilla")).status_code == 403
    assert subir(cliente, planilla(["Ana", "Soto", "5°B"])).status_code == 403
    assert cliente.enviar(reverse("carga:confirmar"), {"token": "x"}).status_code == 403


def test_la_lista_enlaza_la_carga(admin):
    assert reverse("carga:inicio") in admin.get(reverse("estudiantes:lista")).content.decode()
