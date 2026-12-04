"""US1 · Trabajar solo con los datos de mi colegio: gestión de salas."""

from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import Sala
from talent.colegios.contexto import en_colegio

from .conftest import crear_sala


def _salas(colegio):
    with en_colegio(colegio):
        return list(Sala.objects.values_list("nombre", flat=True))


def test_la_lista_muestra_solo_las_salas_del_colegio(cliente, admin_a, colegio_a, colegio_b):
    crear_sala(colegio_a, "Gimnasio A")
    crear_sala(colegio_b, "Biblioteca B")
    cliente.force_login(admin_a)
    html = cliente.get(reverse("salas:lista")).content.decode()
    assert "Gimnasio A" in html
    assert "Biblioteca B" not in html


def test_crear_sala(cliente, admin_a, colegio_a):
    cliente.force_login(admin_a)
    respuesta = cliente.enviar(
        reverse("salas:nueva"), {"nombre": "  Laboratorio   de Ciencias "}, follow=True
    )
    assert "Sala «Laboratorio de Ciencias» creada." in respuesta.content.decode()
    assert _salas(colegio_a) == ["Laboratorio de Ciencias"]
    assert Evento.objects.filter(accion=Evento.Accion.SALA_CREADA, colegio=colegio_a, actor=admin_a).exists()


def test_nombre_duplicado_sin_distinguir_mayusculas_ni_espacios(cliente, admin_a, colegio_a, sala_a):
    cliente.force_login(admin_a)
    respuesta = cliente.enviar(reverse("salas:nueva"), {"nombre": "  gimnasio "})
    assert respuesta.status_code == 200
    assert "Ya existe una sala con ese nombre en tu colegio." in respuesta.content.decode()
    assert _salas(colegio_a) == ["Gimnasio"]


def test_el_mismo_nombre_se_permite_en_otro_colegio(cliente, admin_b, colegio_b, sala_a):
    cliente.force_login(admin_b)
    cliente.enviar(reverse("salas:nueva"), {"nombre": "Gimnasio"})
    assert _salas(colegio_b) == ["Gimnasio"]


def test_nombre_obligatorio_y_conserva_lo_escrito(cliente, admin_a, colegio_a):
    cliente.force_login(admin_a)
    vacio = cliente.enviar(reverse("salas:nueva"), {})
    assert "Escribe el nombre de la sala." in vacio.content.decode()
    largo = cliente.enviar(reverse("salas:nueva"), {"nombre": "x" * 81})
    html = largo.content.decode()
    assert "hasta 80 caracteres" in html
    assert "x" * 81 in html  # lo escrito no se pierde
    assert _salas(colegio_a) == []


def test_renombrar_sala(cliente, admin_a, colegio_a, sala_a):
    cliente.force_login(admin_a)
    url = reverse("salas:editar", kwargs={"pk": sala_a.pk})
    assert "Gimnasio" in cliente.get(url).content.decode()
    respuesta = cliente.enviar(url, {"nombre": "Gimnasio Techado"}, follow=True)
    assert "Sala «Gimnasio Techado» actualizada." in respuesta.content.decode()
    assert _salas(colegio_a) == ["Gimnasio Techado"]
    evento = Evento.objects.get(accion=Evento.Accion.SALA_EDITADA)
    assert evento.detalle == {"campos": ["nombre"]}


def test_renombrar_a_un_nombre_existente_muestra_error(cliente, admin_a, colegio_a, sala_a):
    otra = crear_sala(colegio_a, "Biblioteca")
    cliente.force_login(admin_a)
    respuesta = cliente.enviar(reverse("salas:editar", kwargs={"pk": otra.pk}), {"nombre": "GIMNASIO"})
    assert "Ya existe una sala con ese nombre" in respuesta.content.decode()


def test_desactivar_y_reactivar(cliente, admin_a, colegio_a, sala_a):
    cliente.force_login(admin_a)
    respuesta = cliente.enviar(reverse("salas:desactivar", kwargs={"pk": sala_a.pk}), follow=True)
    assert "Sala «Gimnasio» desactivada." in respuesta.content.decode()
    with en_colegio(colegio_a):
        assert Sala.objects.get().activa is False

    cliente.enviar(reverse("salas:reactivar", kwargs={"pk": sala_a.pk}))
    with en_colegio(colegio_a):
        assert Sala.objects.get().activa is True
    acciones = set(Evento.objects.values_list("accion", flat=True))
    assert {Evento.Accion.SALA_DESACTIVADA, Evento.Accion.SALA_REACTIVADA} <= acciones


def test_desactivar_con_htmx_devuelve_la_fila(cliente, admin_a, sala_a):
    cliente.force_login(admin_a)
    respuesta = cliente.enviar(reverse("salas:desactivar", kwargs={"pk": sala_a.pk}), HTTP_HX_REQUEST="true")
    html = respuesta.content.decode()
    assert respuesta.status_code == 200
    assert html.strip().startswith("<tr")
    assert "Inactiva" in html and "Sala desactivada." in html


def test_desactivar_por_get_no_esta_permitido(cliente, admin_a, sala_a):
    cliente.force_login(admin_a)
    assert cliente.get(reverse("salas:desactivar", kwargs={"pk": sala_a.pk})).status_code == 405


def test_el_docente_no_gestiona_salas(cliente, docente_a, sala_a):
    cliente.force_login(docente_a)
    assert cliente.get(reverse("salas:lista")).status_code == 403
    assert cliente.enviar(reverse("salas:nueva"), {"nombre": "Nueva"}).status_code == 403
    assert cliente.enviar(reverse("salas:desactivar", kwargs={"pk": sala_a.pk})).status_code == 403
    assert Evento.objects.filter(accion=Evento.Accion.ACCESO_ROL_DENEGADO, actor=docente_a).count() == 3
    assert "Salas" not in cliente.get(reverse("colegios:panel")).content.decode()


def test_sin_sesion_redirige_al_login(cliente):
    respuesta = cliente.get(reverse("salas:lista"))
    assert respuesta.status_code == 302
    assert respuesta.url.startswith(reverse("cuentas:entrar"))
