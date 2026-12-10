"""US7 · Rotación de llaves (spec 008, FR-014)."""

import io

import pytest
from cryptography.fernet import Fernet, InvalidToken
from django.core.management import call_command
from django.db import connection

from talent.auditoria.models import Evento
from talent.catalogos.models import Estudiante
from talent.catalogos.services.estudiantes import buscar
from talent.colegios.contexto import en_colegio, plataforma
from talent.cuentas.models import DispositivoTOTP

from .conftest import activar_mfa, crear_usuario
from .fabricas import clase_completa, crear_bitacora, crear_estudiante, registrar

VIEJA, NUEVA = Fernet.generate_key().decode(), Fernet.generate_key().decode()


@pytest.fixture
def datos(settings, colegio_a):
    settings.CIFRADO_LLAVES = [VIEJA]
    clase = clase_completa(colegio_a)
    estudiante = crear_estudiante(colegio_a, nombres="Martina", rut="12345678-5", correo="m@colegio.cl")
    registrar(clase, estudiante, presente=False, nota="Control médico")
    crear_bitacora(clase, texto="Ensayo general")
    activar_mfa(crear_usuario("mfa@ejemplo.cl"))
    return estudiante


def _crudos():
    consultas = [
        "SELECT rut FROM catalogos_estudiante WHERE rut IS NOT NULL",
        "SELECT correo FROM catalogos_estudiante WHERE correo IS NOT NULL",
        "SELECT nota FROM clases_asistencia WHERE nota IS NOT NULL",
        "SELECT texto FROM clases_bitacora",
        "SELECT secreto FROM cuentas_dispositivototp",
    ]
    with plataforma(), connection.cursor() as cursor:  # lectura cruda: RLS la limitaría al colegio activo
        valores = []
        for consulta in consultas:
            cursor.execute(consulta)
            valores += [v for (v,) in cursor.fetchall()]
    return valores


def _se_leen_con(llave):
    try:
        tokens = _crudos()
        assert len(tokens) == 5  # si RLS ocultara filas, la prueba pasaría sin probar nada
        for token in tokens:
            Fernet(llave.encode()).decrypt(token.encode())
    except InvalidToken:
        return False
    return True


def test_rotar_deja_todo_con_la_llave_nueva(settings, datos, colegio_a):
    settings.CIFRADO_LLAVES = [NUEVA, VIEJA]
    salida = io.StringIO()
    call_command("rotar_llaves", stdout=salida)
    assert "Prueba" in salida.getvalue() and not _se_leen_con(NUEVA)  # la prueba no cambia nada

    call_command("rotar_llaves", "--aplicar", stdout=salida)
    assert "1 estudiantes con RUT o correo, 1 notas, 1 bitácoras y 1 secretos" in salida.getvalue()
    assert _se_leen_con(NUEVA) and not _se_leen_con(VIEJA)
    settings.CIFRADO_LLAVES = [NUEVA]  # la vieja ya se puede retirar
    with en_colegio(colegio_a):
        estudiante = Estudiante.objects.get(pk=datos.pk)
        assert (estudiante.rut, estudiante.correo) == ("12345678-5", "m@colegio.cl")
    assert len(DispositivoTOTP.objects.get().secreto) == 32
    assert Evento.objects.get(accion=Evento.Accion.LLAVES_ROTADAS).detalle["notas"] == 1


def test_cambiar_la_llave_del_indice_ciego(settings, datos, colegio_a):
    settings.INDICE_CIEGO_LLAVE = "una-llave-nueva-para-el-indice-ciego-de-prueba"
    with en_colegio(colegio_a):
        assert not buscar("12.345.678-5").exists()  # con la llave nueva el índice viejo no calza
    call_command("rotar_llaves", "--aplicar", stdout=io.StringIO())
    with en_colegio(colegio_a):
        assert list(buscar("12.345.678-5")) == [datos]
