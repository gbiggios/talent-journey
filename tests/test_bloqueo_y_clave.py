"""US3 · Bloqueo por intentos (FR-013, FR-014).

US4 · Recuperar y cambiar la clave (FR-012, FR-015, FR-016).
"""

import re

from django.core import mail
from django.urls import reverse

from talent.auditoria.models import Evento

from .conftest import CLAVE, entrar

CLAVE_NUEVA = "otra-clave-nueva-y-larga"
CLAVE_INCORRECTA = "no-es-la-actual-1"


def _entrar(cliente, email, clave, ip="10.0.0.1"):
    return cliente.enviar(reverse("cuentas:entrar"), {"username": email, "password": clave}, REMOTE_ADDR=ip)


# --- Bloqueo ----------------------------------------------------------------------------------------------


def test_cinco_fallos_bloquean_aunque_la_clave_sea_correcta(cliente, docente_a):
    for _ in range(5):
        _entrar(cliente, docente_a.email, "clave-equivocada-123")
    respuesta = _entrar(cliente, docente_a.email, CLAVE)
    assert respuesta.status_code == 429
    assert "Demasiados intentos" in respuesta.content.decode()
    assert "_auth_user_id" not in cliente.session
    eventos = Evento.objects.filter(accion=Evento.Accion.CUENTA_BLOQUEADA)
    assert eventos.exists()
    assert all("@" not in str(e.detalle) and len(e.detalle["correo_hmac"]) == 32 for e in eventos)


def test_mayusculas_no_evaden_el_limite(cliente, docente_a):
    for i in range(5):
        email = docente_a.email.upper() if i % 2 else docente_a.email
        _entrar(cliente, email, "clave-equivocada-123")
    assert _entrar(cliente, docente_a.email, CLAVE).status_code == 429


def test_el_bloqueo_es_por_cuenta_e_ip(cliente, otro_cliente, docente_a):
    for _ in range(5):
        _entrar(cliente, docente_a.email, "clave-equivocada-123", ip="10.0.0.1")
    respuesta = _entrar(otro_cliente, docente_a.email, CLAVE, ip="10.0.0.2")
    assert respuesta.status_code == 302  # desde otro origen no se bloquea a la persona legítima


def test_un_ingreso_correcto_reinicia_el_contador(cliente, otro_cliente, docente_a):
    for _ in range(4):
        _entrar(cliente, docente_a.email, "clave-equivocada-123")
    assert _entrar(cliente, docente_a.email, CLAVE).status_code == 302
    for _ in range(4):
        _entrar(otro_cliente, docente_a.email, "clave-equivocada-123")
    assert _entrar(otro_cliente, docente_a.email, CLAVE).status_code == 302


def test_mensaje_identico_exista_o_no_la_cuenta(cliente, otro_cliente, docente_a):
    def error(respuesta):
        return re.search(r'alert-danger" role="alert">([^<]+)<', respuesta.content.decode()).group(1)

    existente = _entrar(cliente, docente_a.email, "clave-equivocada-123")
    inexistente = _entrar(otro_cliente, "nadie@ejemplo.cl", "clave-equivocada-123")
    assert error(existente) == error(inexistente) == "Correo o contraseña incorrectos. "


# --- Recuperar la clave -----------------------------------------------------------------------------------


def _enlace_recuperacion():
    return re.search(r"https?://[^/]+(/clave/recuperar/[^\s]+/)", mail.outbox[-1].body).group(1)


def test_recuperar_mensaje_generico_y_solo_cuentas_activas(cliente, docente_a, admin_a):
    respuesta = cliente.enviar(reverse("cuentas:recuperar"), {"email": "nadie@ejemplo.cl"}, follow=True)
    assert "Si la cuenta existe" in respuesta.content.decode()
    assert not mail.outbox
    admin_a.is_active = False
    admin_a.save()
    cliente.enviar(reverse("cuentas:recuperar"), {"email": admin_a.email})
    assert not mail.outbox
    cliente.enviar(reverse("cuentas:recuperar"), {"email": docente_a.email})
    assert mail.outbox[-1].to == [docente_a.email]
    assert Evento.objects.filter(accion=Evento.Accion.CLAVE_RECUPERACION_SOLICITADA).count() == 3


def test_recuperar_cambia_la_clave_cierra_sesiones_y_el_enlace_no_se_repite(cliente, otro_cliente, docente_a):
    entrar(otro_cliente, docente_a)  # sesión abierta en otro dispositivo
    cliente.enviar(reverse("cuentas:recuperar"), {"email": docente_a.email})
    enlace = _enlace_recuperacion()
    formulario = cliente.get(enlace, follow=True)
    url_form = formulario.redirect_chain[-1][0] if formulario.redirect_chain else enlace
    respuesta = cliente.enviar(url_form, {"new_password1": CLAVE_NUEVA, "new_password2": CLAVE_NUEVA})
    assert respuesta.status_code == 302
    docente_a.refresh_from_db()
    assert docente_a.check_password(CLAVE_NUEVA)
    assert otro_cliente.get("/").status_code == 302  # la otra sesión quedó cerrada
    assert "no es válido" in cliente.get(enlace, follow=True).content.decode()
    assert Evento.objects.filter(accion=Evento.Accion.CLAVE_RESTABLECIDA, actor=docente_a).exists()


def test_la_clave_nueva_sigue_la_politica(cliente, docente_a):
    cliente.enviar(reverse("cuentas:recuperar"), {"email": docente_a.email})
    formulario = cliente.get(_enlace_recuperacion(), follow=True)
    url_form = formulario.redirect_chain[-1][0]
    respuesta = cliente.enviar(url_form, {"new_password1": "123456789012", "new_password2": "123456789012"})
    assert "completamente numérica" in respuesta.content.decode()


# --- Cambiar la clave -------------------------------------------------------------------------------------


def test_cambiar_clave_mantiene_esta_sesion_y_cierra_las_demas(cliente, otro_cliente, docente_a):
    entrar(cliente, docente_a)
    entrar(otro_cliente, docente_a)
    respuesta = cliente.enviar(
        reverse("cuentas:cambiar_clave"),
        {"old_password": CLAVE, "new_password1": CLAVE_NUEVA, "new_password2": CLAVE_NUEVA},
        follow=True,
    )
    assert "Tu contraseña se cambió" in respuesta.content.decode()
    assert cliente.get("/").status_code == 200
    assert otro_cliente.get("/").status_code == 302
    assert Evento.objects.filter(accion=Evento.Accion.CLAVE_CAMBIADA, actor=docente_a).exists()


def test_cambiar_clave_exige_la_actual(cliente, docente_a):
    entrar(cliente, docente_a)
    respuesta = cliente.enviar(
        reverse("cuentas:cambiar_clave"),
        {"old_password": CLAVE_INCORRECTA, "new_password1": CLAVE_NUEVA, "new_password2": CLAVE_NUEVA},
    )
    assert respuesta.status_code == 200
    docente_a.refresh_from_db()
    assert docente_a.check_password(CLAVE)
