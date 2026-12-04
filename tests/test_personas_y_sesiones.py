"""US5 · Personas del colegio (FR-017–FR-020) y US6 · sesiones (FR-021, FR-022)."""

import time

from django.conf import settings
from django.urls import reverse

from talent.auditoria.models import Evento
from talent.colegios.models import Membresia
from talent.cuentas.middleware import CLAVE_ACTIVIDAD

from .conftest import ADMIN, CLAVE, crear_usuario, entrar


def _membresia(usuario, colegio):
    return Membresia.objects.get(usuario=usuario, colegio=colegio)


# --- Personas ---------------------------------------------------------------------------------------------


def test_lista_solo_personas_del_colegio(cliente, admin_a, docente_a, admin_b):
    entrar(cliente, admin_a)
    html = cliente.get(reverse("personas:lista")).content.decode()
    assert docente_a.email in html and admin_a.email in html
    assert admin_b.email not in html


def test_desactivar_corta_el_acceso_en_la_siguiente_accion(
    cliente, otro_cliente, admin_a, docente_a, colegio_a
):
    entrar(otro_cliente, docente_a)
    assert otro_cliente.get("/").status_code == 200
    entrar(cliente, admin_a)
    membresia = _membresia(docente_a, colegio_a)
    respuesta = cliente.enviar(
        reverse("personas:desactivar_membresia", kwargs={"pk": membresia.pk}), follow=True
    )
    assert "ya no puede entrar a este colegio" in respuesta.content.decode()
    assert otro_cliente.get("/").url == reverse("colegios:elegir")
    assert Evento.objects.filter(
        accion=Evento.Accion.MEMBRESIA_DESACTIVADA, recurso_id=str(membresia.pk)
    ).exists()

    cliente.enviar(reverse("personas:reactivar_membresia", kwargs={"pk": membresia.pk}))
    assert otro_cliente.get("/").status_code == 200


def test_desactivar_no_afecta_otros_colegios(cliente, otro_cliente, admin_a, multi, colegio_a, colegio_b):
    entrar(cliente, admin_a)
    cliente.enviar(reverse("personas:desactivar_membresia", kwargs={"pk": _membresia(multi, colegio_a).pk}))
    assert _membresia(multi, colegio_b).activa


def test_no_puede_desactivarse_a_si_misma(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    membresia = _membresia(admin_a, colegio_a)
    respuesta = cliente.enviar(
        reverse("personas:desactivar_membresia", kwargs={"pk": membresia.pk}), follow=True
    )
    assert "No puedes desactivar tu propia cuenta." in respuesta.content.decode()
    assert _membresia(admin_a, colegio_a).activa


def test_el_colegio_conserva_al_menos_una_admin(cliente, admin_a, colegio_a):
    otra = crear_usuario("otra.admin@ejemplo.cl", "Otra Admin", (colegio_a, ADMIN))
    entrar(cliente, admin_a)
    cliente.enviar(reverse("personas:desactivar_membresia", kwargs={"pk": _membresia(otra, colegio_a).pk}))
    assert not _membresia(otra, colegio_a).activa  # quedaba admin_a: se permite
    entrar(cliente, otra)  # otra ya no puede entrar a este colegio
    assert cliente.get(reverse("personas:lista")).status_code == 302


def test_docente_no_gestiona_personas(cliente, docente_a):
    entrar(cliente, docente_a)
    assert cliente.get(reverse("personas:lista")).status_code == 403


def test_operador_desactiva_una_cuenta_y_pierde_toda_sesion(cliente, otro_cliente, docente_a, operador):
    entrar(otro_cliente, docente_a)
    entrar(cliente, operador)
    url = reverse("admin:cuentas_usuario_change", args=[docente_a.pk])
    datos = {"email": docente_a.email, "nombre": docente_a.nombre}  # is_active ausente = desmarcado
    assert cliente.enviar(url, datos).status_code == 302
    respuesta = otro_cliente.get("/")
    assert respuesta.status_code == 302 and respuesta.url.startswith(reverse("cuentas:entrar"))
    docente_a.refresh_from_db()
    assert not docente_a.is_active and docente_a.version_sesion == 1


# --- Sesiones ---------------------------------------------------------------------------------------------


def _envejecer(cliente, segundos):
    sesion = cliente.session
    sesion[CLAVE_ACTIVIDAD] = int(time.time()) - segundos
    sesion.save()


def test_admin_vence_a_los_30_minutos_sin_uso(cliente, admin_a):
    entrar(cliente, admin_a)
    cliente.get("/")
    _envejecer(cliente, settings.INACTIVIDAD_ADMIN + 1)
    respuesta = cliente.get("/", follow=True)
    assert "Tu sesión venció por inactividad" in respuesta.content.decode()
    assert Evento.objects.filter(accion=Evento.Accion.SESION_VENCIDA, actor=admin_a).exists()


def test_docente_sigue_dentro_tras_30_minutos_y_vence_a_las_8_horas(cliente, docente_a):
    entrar(cliente, docente_a)
    cliente.get("/")
    _envejecer(cliente, settings.INACTIVIDAD_ADMIN + 60)
    assert cliente.get("/").status_code == 200
    _envejecer(cliente, settings.INACTIVIDAD_DOCENTE + 1)
    assert cliente.get("/").status_code == 302


def test_el_login_ignora_un_next_externo(cliente, docente_a):
    respuesta = cliente.enviar(
        reverse("cuentas:entrar"),
        {
            "username": docente_a.email,
            "password": CLAVE,
            "next": "https://malo.ejemplo.com/",
        },
    )
    assert respuesta.status_code == 302 and respuesta.url == reverse("colegios:panel")
