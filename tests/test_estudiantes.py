"""US2 · Estudiantes (FR-006–FR-010). Primeros datos de NNA: minimización y cifrado."""

import re

from django.db import connection
from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import Estudiante
from talent.colegios.contexto import en_colegio, plataforma

from .conftest import entrar
from .fabricas import crear_estudiante

RUT = "12.345.678-5"
RUT_NORMALIZADO = "12345678-5"


def _alta(cliente, **extra):
    datos = {"nombres": "Martina", "apellidos": "Soto Pérez", "curso": "5°B", "rut": "", "correo": ""}
    datos.update(extra)
    return cliente.enviar(reverse("estudiantes:nuevo"), datos, follow=True)


def _estudiantes(colegio):
    with en_colegio(colegio):
        return list(Estudiante.objects.all())


def test_alta_sin_rut(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    assert "Martina Soto Pérez quedó registrada/o." in _alta(cliente).content.decode()
    (estudiante,) = _estudiantes(colegio_a)
    assert estudiante.rut is None and estudiante.rut_indice is None


def test_rut_se_normaliza_y_valida(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    _alta(cliente, rut="12.345.678-5 ", correo="MARTINA@Colegio.CL")
    (estudiante,) = _estudiantes(colegio_a)
    assert estudiante.rut == RUT_NORMALIZADO and estudiante.correo == "martina@colegio.cl"
    respuesta = _alta(cliente, nombres="Otra", rut="12.345.678-4")
    assert "dígito verificador" in respuesta.content.decode()


def test_rut_unico_por_colegio_pero_no_entre_colegios(cliente, otro_cliente, admin_a, admin_b, colegio_b):
    entrar(cliente, admin_a)
    _alta(cliente, rut=RUT)
    assert (
        "Ya hay un estudiante con ese RUT"
        in _alta(cliente, nombres="Otra", rut="12345678-5").content.decode()
    )
    entrar(otro_cliente, admin_b)
    _alta(otro_cliente, rut=RUT)
    assert len(_estudiantes(colegio_b)) == 1


def test_el_indice_ciego_no_se_cruza_entre_colegios(colegio_a, colegio_b):
    a = crear_estudiante(colegio_a, rut=RUT_NORMALIZADO)
    b = crear_estudiante(colegio_b, rut=RUT_NORMALIZADO)
    assert a.rut_indice and b.rut_indice and a.rut_indice != b.rut_indice


def test_rut_y_correo_cifrados_en_la_base(colegio_a):
    crear_estudiante(colegio_a, rut=RUT_NORMALIZADO, correo="martina.soto@colegio.cl")
    with plataforma(), connection.cursor() as cur:  # lectura cruda: RLS la limitaría al colegio activo
        cur.execute("SELECT rut, correo, rut_indice FROM catalogos_estudiante")
        rut, correo, indice = cur.fetchone()
    for guardado in (rut, correo, indice):
        assert "12345678" not in guardado and "martina" not in guardado and "@" not in guardado


def test_busqueda_por_nombre_y_por_rut(cliente, admin_a, colegio_a):
    crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto", rut=RUT_NORMALIZADO)
    crear_estudiante(colegio_a, nombres="Tomás", apellidos="Reyes")
    entrar(cliente, admin_a)
    por_nombre = cliente.get(reverse("estudiantes:lista"), {"q": "soto mart"}).content.decode()
    assert "Soto" in por_nombre and "Reyes" not in por_nombre
    por_rut = cliente.get(reverse("estudiantes:lista"), {"q": RUT}).content.decode()
    assert "Soto" in por_rut and "Reyes" not in por_rut


def test_filtro_por_curso_y_paginacion(cliente, admin_a, colegio_a):
    for i in range(55):
        crear_estudiante(colegio_a, apellidos=f"Apellido{i:02d}", curso="6°A" if i % 2 else "5°B")
    entrar(cliente, admin_a)
    pagina1 = cliente.get(reverse("estudiantes:lista")).content.decode()
    assert "Página 1 de 2" in pagina1
    seis = cliente.get(reverse("estudiantes:lista"), {"curso": "6°A"}).content.decode()
    assert seis.count("<tr>") - 1 == 27


def test_editar_y_auditoria_sin_datos_personales(cliente, admin_a, colegio_a):
    estudiante = crear_estudiante(colegio_a, nombres="Martina", apellidos="Soto", curso="5°B")
    entrar(cliente, admin_a)
    url = reverse("estudiantes:editar", kwargs={"pk": estudiante.pk})
    cliente.enviar(url, {"nombres": "Martina", "apellidos": "Soto", "curso": "6°B", "rut": RUT, "correo": ""})
    estudiante.refresh_from_db()
    assert estudiante.curso == "6°B" and estudiante.rut == RUT_NORMALIZADO
    evento = Evento.objects.get(accion=Evento.Accion.ESTUDIANTE_EDITADO)
    assert evento.detalle == {"campos": ["curso", "rut"]}
    assert "Martina" not in str(evento.detalle) and "12345678" not in str(evento.detalle)


def test_desactivar_y_reactivar(cliente, admin_a, colegio_a):
    estudiante = crear_estudiante(colegio_a, apellidos="Retirada")
    entrar(cliente, admin_a)
    cliente.enviar(reverse("estudiantes:desactivar", kwargs={"pk": estudiante.pk}), follow=True)
    assert "Retirada" not in cliente.get(reverse("estudiantes:lista")).content.decode()
    assert "Retirada" in cliente.get(reverse("estudiantes:lista"), {"estado": "inactivos"}).content.decode()
    cliente.enviar(reverse("estudiantes:reactivar", kwargs={"pk": estudiante.pk}))
    estudiante.refresh_from_db()
    assert estudiante.activo


def test_no_se_piden_otros_datos_personales(cliente, admin_a):
    entrar(cliente, admin_a)
    html = cliente.get(reverse("estudiantes:nuevo")).content.decode()
    formulario = html.split('<form method="post"')[-1]
    campos = set(re.findall(r'<(?:input|select|textarea)[^>]*name="(\w+)"', formulario)) - {
        "csrfmiddlewaretoken"
    }
    assert campos == {"nombres", "apellidos", "curso", "rut", "correo"}


def test_docente_no_ve_estudiantes(cliente, docente_a):
    entrar(cliente, docente_a)
    assert cliente.get(reverse("estudiantes:lista")).status_code == 403
