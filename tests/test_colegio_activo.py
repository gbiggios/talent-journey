"""US3 · Elegir el colegio activo, y el inicio y cierre de sesión."""

from django.urls import reverse

from talent.auditoria.models import Evento
from talent.colegios.models import Colegio, Membresia

from .conftest import CLAVE, crear_usuario, entrar


def _entrar(cliente, email, clave=CLAVE, **extra):
    return cliente.enviar(reverse("cuentas:entrar"), {"username": email, "password": clave}, **extra)


def test_con_una_membresia_entra_directo_al_panel(cliente, docente_a, colegio_a):
    respuesta = _entrar(cliente, "DOCENTE.A@ejemplo.cl", follow=True)
    html = respuesta.content.decode()
    assert respuesta.redirect_chain[-1][0] == reverse("colegios:panel")
    assert "Colegio A" in html
    assert Evento.objects.filter(accion=Evento.Accion.SESION_INICIADA, actor=docente_a).exists()


def test_una_administradora_pasa_primero_por_la_verificacion(cliente, admin_a):
    respuesta = _entrar(cliente, admin_a.email, follow=True)
    assert respuesta.redirect_chain[-1][0] == reverse("cuentas:configurar_mfa")


def test_con_varias_membresias_elige_y_cambia_de_colegio(cliente, multi, colegio_a, colegio_b):
    respuesta = _entrar(cliente, multi.email, follow=True)
    assert respuesta.redirect_chain[-1][0] == reverse("colegios:elegir")

    respuesta = cliente.enviar(reverse("colegios:elegir"), {"colegio": colegio_a.pk}, follow=True)
    assert 'data-prueba="colegio-activo">Colegio A<' in respuesta.content.decode()
    respuesta = cliente.enviar(reverse("colegios:elegir"), {"colegio": colegio_b.pk}, follow=True)
    assert 'data-prueba="colegio-activo">Colegio B<' in respuesta.content.decode()

    acciones = list(Evento.objects.filter(actor=multi).order_by("fecha").values_list("accion", flat=True))
    assert acciones[-2:] == [Evento.Accion.COLEGIO_ELEGIDO, Evento.Accion.COLEGIO_CAMBIADO]


def test_no_se_puede_activar_un_colegio_ajeno(cliente, admin_a, colegio_b):
    entrar(cliente, admin_a)
    respuesta = cliente.enviar(reverse("colegios:elegir"), {"colegio": colegio_b.pk})
    assert respuesta.status_code == 403
    assert "No tienes permiso" in respuesta.content.decode()
    assert Evento.objects.filter(accion=Evento.Accion.COLEGIO_ELECCION_DENEGADA, actor=admin_a).exists()


def test_valor_invalido_al_elegir_colegio(cliente, admin_a):
    entrar(cliente, admin_a)
    assert cliente.enviar(reverse("colegios:elegir"), {"colegio": "no-es-un-uuid"}).status_code == 403


def test_sin_membresias_vigentes_no_entra(cliente, db):
    crear_usuario("suelto@ejemplo.cl", "Sin colegio")
    respuesta = _entrar(cliente, "suelto@ejemplo.cl")
    assert respuesta.status_code == 200
    assert "no tiene acceso a ningún colegio activo" in respuesta.content.decode()
    assert "_auth_user_id" not in cliente.session


def test_colegio_suspendido_corta_el_acceso_en_la_siguiente_peticion(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    assert cliente.get(reverse("salas:lista")).status_code == 200
    Colegio.objects.filter(pk=colegio_a.pk).update(estado=Colegio.Estado.SUSPENDIDO)
    respuesta = cliente.get(reverse("salas:lista"), follow=True)
    assert respuesta.redirect_chain[-1][0] == reverse("colegios:elegir")
    assert "No tienes acceso a ningún colegio activo" in respuesta.content.decode()


def test_membresia_desactivada_corta_el_acceso(cliente, admin_a):
    entrar(cliente, admin_a)
    Membresia.objects.filter(usuario=admin_a).update(activa=False)
    respuesta = cliente.get(reverse("colegios:panel"))
    assert respuesta.status_code == 302 and respuesta.url == reverse("colegios:elegir")


def test_credenciales_incorrectas_mensaje_generico_y_auditoria(cliente, admin_a):
    respuesta = _entrar(cliente, admin_a.email, "clave-equivocada-123")
    assert "Correo o contraseña incorrectos." in respuesta.content.decode()
    inexistente = _entrar(cliente, "nadie@ejemplo.cl", "clave-equivocada-123")
    assert "Correo o contraseña incorrectos." in inexistente.content.decode()

    fallidos = Evento.objects.filter(accion=Evento.Accion.SESION_FALLIDA)
    assert fallidos.count() == 2
    for evento in fallidos:
        assert "@" not in str(evento.detalle)  # nunca el correo en claro
        assert len(evento.detalle["correo_hmac"]) == 32


def test_cerrar_sesion_solo_por_post(cliente, admin_a):
    entrar(cliente, admin_a)
    assert cliente.get(reverse("cuentas:salir")).status_code == 405
    respuesta = cliente.enviar(reverse("cuentas:salir"))
    assert respuesta.status_code == 302
    assert "_auth_user_id" not in cliente.session
    assert Evento.objects.filter(accion=Evento.Accion.SESION_CERRADA, actor=admin_a).exists()
