"""US2 · Pasar lista (FR-009–FR-013). La asistencia y su motivo son datos de NNA (plan §3)."""

from datetime import datetime, time, timedelta

from django.db import connection
from django.urls import reverse
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.catalogos.models import AnioEscolar
from talent.clases.models import Asistencia
from talent.colegios.contexto import en_colegio, plataforma
from talent.colegios.models import Membresia

from .conftest import entrar
from .fabricas import (
    crear_anio,
    crear_anio_en_curso,
    crear_clase,
    crear_estudiante,
    crear_taller,
    hoy,
    inscribir,
    registrar,
)


def _taller_de(usuario, colegio, anio):
    return crear_taller(colegio, anio=anio, docente=Membresia.objects.get(usuario=usuario, colegio=colegio))


def _asistencias(clase):
    with en_colegio(clase.colegio):
        return {a.estudiante_id: a for a in Asistencia.objects.filter(clase=clase)}


def _lista(cliente, clase, marcas):
    """`marcas`: {estudiante: "presente" | ("ausente", motivo, nota)}."""
    datos = {}
    for estudiante, marca in marcas.items():
        estado, motivo, nota = (marca, "", "") if marca == "presente" else marca
        datos.update(
            {
                f"estado_{estudiante.pk}": estado,
                f"motivo_{estudiante.pk}": motivo,
                f"nota_{estudiante.pk}": nota,
            }
        )
    url = reverse("clases:asistencia", kwargs={"pk": clase.pk})
    return cliente.enviar(url, datos, follow=True).content.decode()


def _dar_de_baja(inscripcion, dia):
    with en_colegio(inscripcion.colegio):
        inscripcion.activa = False
        inscripcion.baja = timezone.make_aware(datetime.combine(dia, time(12, 0)))
        inscripcion.save()


def test_nomina_vigente_a_la_fecha_de_la_clase(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    clase = crear_clase(taller, fecha=hoy() - timedelta(days=10))
    desde_inicio = crear_estudiante(colegio_a, apellidos="Inicio")
    inscribir(taller, desde_inicio)
    inscribir(taller, crear_estudiante(colegio_a, apellidos="Tardio"), alta=hoy() - timedelta(days=5))
    _dar_de_baja(
        inscribir(taller, crear_estudiante(colegio_a, apellidos="BajaDespues")), hoy() - timedelta(days=3)
    )
    _dar_de_baja(
        inscribir(taller, crear_estudiante(colegio_a, apellidos="BajaAntes")), hoy() - timedelta(days=20)
    )
    inactivo = crear_estudiante(colegio_a, apellidos="Inactivo")
    inscribir(taller, inactivo)
    registrado_inactivo = crear_estudiante(colegio_a, apellidos="ConRegistro")
    inscribir(taller, registrado_inactivo)
    registrar(clase, registrado_inactivo)
    with en_colegio(colegio_a):
        for estudiante in (inactivo, registrado_inactivo):
            estudiante.activo = False
            estudiante.save()
    entrar(cliente, admin_a)
    html = cliente.get(reverse("clases:asistencia", kwargs={"pk": clase.pk})).content.decode()
    for presente in ("Inicio", "BajaDespues", "ConRegistro"):
        assert presente in html
    for ausente in ("Tardio", "BajaAntes", "Inactivo"):
        assert ausente not in html


def test_docente_pasa_lista_y_la_vuelve_a_ver(cliente, docente_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = _taller_de(docente_a, colegio_a, anio)
    clase = crear_clase(taller)
    martina = crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto")
    tomas = crear_estudiante(colegio_a, nombres="Tomás", apellidos="Reyes")
    for estudiante in (martina, tomas):
        inscribir(taller, estudiante)
    entrar(cliente, docente_a)
    url = reverse("clases:asistencia", kwargs={"pk": clase.pk})
    antes = cliente.get(url).content.decode()
    assert f'id="presente_{martina.pk}" value="presente" checked' in antes  # presentes por defecto
    assert "no registres diagnósticos" in antes
    html = _lista(cliente, clase, {martina: ("ausente", "salud", "Control médico"), tomas: "presente"})
    assert "Asistencia registrada (2 estudiantes)." in html
    registros = _asistencias(clase)
    assert not registros[martina.pk].presente and registros[martina.pk].motivo == "salud"
    assert registros[martina.pk].nota == "Control médico" and registros[tomas.pk].presente
    despues = cliente.get(url).content.decode()
    assert f'id="ausente_{martina.pk}" value="ausente" checked' in despues and "Control médico" in despues
    assert Evento.objects.get(accion=Evento.Accion.ASISTENCIA_REGISTRADA).detalle == {"registrados": 2}


def test_corregir_borra_motivo_y_queda_auditado_sin_datos_personales(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    clase = crear_clase(taller)
    martina = crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto")
    inscribir(taller, martina)
    registrar(clase, martina, presente=False, motivo="salud", nota="Resfrío")
    entrar(cliente, admin_a)
    assert "Asistencia corregida (1 cambios)." in _lista(cliente, clase, {martina: "presente"})
    registro = _asistencias(clase)[martina.pk]
    assert registro.presente and registro.motivo == "" and registro.nota is None
    evento = Evento.objects.get(accion=Evento.Accion.ASISTENCIA_MODIFICADA)
    assert evento.detalle == {"cambios": 1, "estudiantes": [str(martina.pk)]}
    assert "Martina" not in str(evento.detalle) and "Resfrío" not in str(evento.detalle)


def test_guardar_sin_cambios_no_toca_los_motivos(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    clase = crear_clase(taller)
    martina, tomas = crear_estudiante(colegio_a), crear_estudiante(colegio_a)
    for estudiante in (martina, tomas):
        inscribir(taller, estudiante)
    registrar(clase, martina, presente=False, motivo="familiar", nota="Viaje")
    registrar(clase, tomas)
    entrar(cliente, admin_a)
    mismo = {martina: ("ausente", "familiar", "Viaje"), tomas: "presente"}
    assert "No había cambios" in _lista(cliente, clase, mismo)
    _lista(cliente, clase, {martina: ("ausente", "familiar", "Viaje"), tomas: ("ausente", "otro", "")})
    registros = _asistencias(clase)
    assert registros[martina.pk].motivo == "familiar" and registros[martina.pk].nota == "Viaje"
    assert not registros[tomas.pk].presente and registros[tomas.pk].motivo == "otro"
    assert Evento.objects.get(accion=Evento.Accion.ASISTENCIA_MODIFICADA).detalle["estudiantes"] == [
        str(tomas.pk)
    ]


def test_clase_futura_suspendida_o_de_anio_cerrado(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    estudiante = crear_estudiante(colegio_a)
    inscribir(taller, estudiante)
    futura = crear_clase(taller, fecha=hoy() + timedelta(days=1))
    suspendida = crear_clase(taller, fecha=hoy() - timedelta(days=1), suspendida=True)
    cerrado = crear_anio(colegio_a, 2020, AnioEscolar.Estado.CERRADO)
    taller_cerrado = crear_taller(colegio_a, anio=cerrado)
    inscribir(taller_cerrado, estudiante)
    vieja = crear_clase(taller_cerrado, fecha=cerrado.inicio + timedelta(days=3))
    entrar(cliente, admin_a)
    assert "se podrá registrar desde ese día" in _lista(cliente, futura, {estudiante: "presente"})
    assert "está suspendida" in _lista(cliente, suspendida, {estudiante: "presente"})
    assert "está cerrado" in _lista(cliente, vieja, {estudiante: "presente"})
    with en_colegio(colegio_a):
        assert not Asistencia.objects.exists()


def test_estudiante_fuera_de_la_nomina_se_ignora(cliente, admin_a, colegio_a, colegio_b):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    clase = crear_clase(taller)
    inscrito = crear_estudiante(colegio_a)
    inscribir(taller, inscrito)
    no_inscrito = crear_estudiante(colegio_a)
    de_otro_colegio = crear_estudiante(colegio_b)
    entrar(cliente, admin_a)
    _lista(cliente, clase, {inscrito: "presente", no_inscrito: "presente", de_otro_colegio: "presente"})
    assert set(_asistencias(clase)) == {inscrito.pk}


def test_nota_larga_se_rechaza_sin_guardar_nada(cliente, admin_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    clase = crear_clase(taller)
    uno, otro = crear_estudiante(colegio_a), crear_estudiante(colegio_a)
    for estudiante in (uno, otro):
        inscribir(taller, estudiante)
    entrar(cliente, admin_a)
    html = _lista(cliente, clase, {uno: "presente", otro: ("ausente", "otro", "x" * 201)})
    assert "supera los 200 caracteres" in html
    assert _asistencias(clase) == {}


def test_otro_docente_no_abre_la_asistencia(cliente, docente_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    ajena = crear_clase(crear_taller(colegio_a, anio=anio))
    entrar(cliente, docente_a)
    assert cliente.get(reverse("clases:asistencia", kwargs={"pk": ajena.pk})).status_code == 404
    assert cliente.enviar(reverse("clases:asistencia", kwargs={"pk": ajena.pk}), {}).status_code == 404
    assert Evento.objects.filter(
        accion=Evento.Accion.ACCESO_ROL_DENEGADO, recurso_id=str(ajena.taller_id)
    ).exists()


def test_la_nota_queda_cifrada(colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = crear_taller(colegio_a, anio=anio)
    registrar(crear_clase(taller), crear_estudiante(colegio_a), presente=False, motivo="salud", nota="Asma")
    with plataforma(), connection.cursor() as cur:  # lectura cruda: RLS la limitaría al colegio activo
        cur.execute("SELECT nota FROM clases_asistencia")
        (nota,) = cur.fetchone()
    assert nota and "Asma" not in nota


def test_mis_talleres_muestra_las_clases(cliente, docente_a, colegio_a):
    anio = crear_anio_en_curso(colegio_a)
    taller = _taller_de(docente_a, colegio_a, anio)
    pendiente = crear_clase(taller, fecha=hoy() - timedelta(days=2))
    crear_clase(taller, fecha=hoy() + timedelta(days=30))  # más de una semana adelante: no se lista
    entrar(cliente, docente_a)
    html = cliente.get(reverse("mis_talleres:detalle", kwargs={"pk": taller.pk})).content.decode()
    assert f"{pendiente.fecha:%d-%m-%Y}" in html and "Pasar lista" in html
    assert f"{hoy() + timedelta(days=30):%d-%m-%Y}" not in html
