"""US1 · Invitar a una persona al colegio (FR-001–FR-006)."""

import hashlib
import re
from datetime import timedelta

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.colegios.contexto import en_colegio, plataforma
from talent.colegios.models import Invitacion, Membresia

from .conftest import CLAVE, entrar

CLAVE_NUEVA = "una-clave-nueva-bien-larga"


def _invitar(cliente, email="nueva@ejemplo.cl", rol="docente"):
    cliente.enviar(reverse("personas:invitar"), {"email": email, "rol": rol})
    return re.search(r"/invitacion/([\w-]+)/", mail.outbox[-1].body).group(1)


def _invitaciones(colegio):
    with en_colegio(colegio):
        return list(Invitacion.objects.all())


def test_invitar_envia_correo_y_guarda_solo_el_hash(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    token = _invitar(cliente, "NUEVA@ejemplo.cl")
    correo = mail.outbox[-1]
    assert correo.to == ["nueva@ejemplo.cl"] and "Colegio A" in correo.subject
    (invitacion,) = _invitaciones(colegio_a)
    assert invitacion.token_hash == hashlib.sha256(token.encode()).hexdigest()
    with plataforma():
        assert token not in str(Invitacion._base_manager.filter(pk=invitacion.pk).values().get())
    evento = Evento.objects.get(accion=Evento.Accion.INVITACION_CREADA)
    assert "@" not in str(evento.detalle) and evento.colegio == colegio_a


def test_aceptar_con_cuenta_nueva(cliente, otro_cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    token = _invitar(cliente)
    url = reverse("cuentas:invitacion", args=[token])
    assert "Crea tu cuenta" in otro_cliente.get(url).content.decode()
    respuesta = otro_cliente.enviar(
        url, {"nombre": "Nueva Docente", "clave1": CLAVE_NUEVA, "clave2": CLAVE_NUEVA}
    )
    assert respuesta.status_code == 302
    usuario = get_user_model().objects.get(email="nueva@ejemplo.cl")
    assert usuario.check_password(CLAVE_NUEVA) and usuario.nombre == "Nueva Docente"
    assert Membresia.objects.get(usuario=usuario, colegio=colegio_a).rol == Membresia.Rol.DOCENTE
    assert "Colegio A" in otro_cliente.get("/").content.decode()  # quedó dentro
    assert Evento.objects.filter(accion=Evento.Accion.INVITACION_ACEPTADA, actor=usuario).exists()


def test_alta_exige_una_clave_segura(cliente, otro_cliente, admin_a):
    entrar(cliente, admin_a)
    url = reverse("cuentas:invitacion", args=[_invitar(cliente)])
    corta = otro_cliente.enviar(url, {"nombre": "X", "clave1": "corta", "clave2": "corta"})
    assert "por lo menos 12 caracteres" in corta.content.decode()
    distinta = otro_cliente.enviar(url, {"nombre": "X", "clave1": CLAVE_NUEVA, "clave2": CLAVE_NUEVA + "x"})
    assert "no coinciden" in distinta.content.decode()
    assert not get_user_model().objects.filter(email="nueva@ejemplo.cl").exists()


def test_cuenta_existente_confirma_su_clave(cliente, otro_cliente, admin_b, docente_a, colegio_b):
    entrar(cliente, admin_b)
    url = reverse("cuentas:invitacion", args=[_invitar(cliente, docente_a.email)])
    assert "Ya tienes una cuenta" in otro_cliente.get(url).content.decode()
    mala = otro_cliente.enviar(url, {"clave": "clave-equivocada-123"})
    assert "La contraseña no es correcta." in mala.content.decode()
    assert otro_cliente.enviar(url, {"clave": CLAVE}).status_code == 302
    assert Membresia.objects.filter(usuario=docente_a, colegio=colegio_b, activa=True).exists()


def test_con_sesion_de_otra_cuenta_no_se_acepta(cliente, otro_cliente, admin_a, docente_a):
    entrar(cliente, admin_a)
    url = reverse("cuentas:invitacion", args=[_invitar(cliente)])
    entrar(otro_cliente, docente_a)
    respuesta = otro_cliente.enviar(url, {"nombre": "Intrusa", "clave1": CLAVE_NUEVA, "clave2": CLAVE_NUEVA})
    assert "Esta invitación es para otra cuenta" in respuesta.content.decode()
    assert not get_user_model().objects.filter(email="nueva@ejemplo.cl").exists()


def test_una_invitacion_sirve_una_sola_vez(cliente, otro_cliente, admin_a):
    entrar(cliente, admin_a)
    url = reverse("cuentas:invitacion", args=[_invitar(cliente)])
    otro_cliente.enviar(url, {"nombre": "Primera", "clave1": CLAVE_NUEVA, "clave2": CLAVE_NUEVA})
    otro_cliente.enviar(reverse("cuentas:salir"))
    assert "no es válida o venció" in otro_cliente.get(url).content.decode()


@pytest.mark.parametrize("estado", ["vencida", "revocada", "colegio_suspendido", "token_falso"])
def test_invitaciones_invalidas_dan_el_mismo_mensaje(cliente, otro_cliente, admin_a, colegio_a, estado):
    entrar(cliente, admin_a)
    token = _invitar(cliente)
    (invitacion,) = _invitaciones(colegio_a)
    if estado == "vencida":
        with plataforma():
            Invitacion._base_manager.filter(pk=invitacion.pk).update(
                expira=timezone.now() - timedelta(minutes=1)
            )
    elif estado == "revocada":
        cliente.enviar(reverse("personas:revocar_invitacion", kwargs={"pk": invitacion.pk}))
    elif estado == "colegio_suspendido":
        colegio_a.estado = colegio_a.Estado.SUSPENDIDO
        colegio_a.save()
    else:
        token = "token-inventado"
    respuesta = otro_cliente.get(reverse("cuentas:invitacion", args=[token]))
    assert "La invitación no es válida o venció" in respuesta.content.decode()
    assert Evento.objects.filter(accion=Evento.Accion.INVITACION_INVALIDA).exists()


def test_vigencia_de_72_horas(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    _invitar(cliente)
    (invitacion,) = _invitaciones(colegio_a)
    assert abs((invitacion.expira - timezone.now()) - settings.INVITACION_VIGENCIA) < timedelta(minutes=1)


def test_reenviar_invalida_el_enlace_anterior(cliente, otro_cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    viejo = _invitar(cliente)
    (invitacion,) = _invitaciones(colegio_a)
    cliente.enviar(reverse("personas:reenviar_invitacion", kwargs={"pk": invitacion.pk}))
    nuevo = re.search(r"/invitacion/([\w-]+)/", mail.outbox[-1].body).group(1)
    assert nuevo != viejo
    assert "no es válida" in otro_cliente.get(reverse("cuentas:invitacion", args=[viejo])).content.decode()
    assert "Crea tu cuenta" in otro_cliente.get(reverse("cuentas:invitacion", args=[nuevo])).content.decode()


def test_invitar_de_nuevo_revoca_la_anterior(cliente, admin_a, colegio_a):
    entrar(cliente, admin_a)
    _invitar(cliente)
    _invitar(cliente)
    estados = sorted(i.estado for i in _invitaciones(colegio_a))
    assert estados == ["pendiente", "revocada"]


def test_no_se_invita_a_quien_ya_es_miembro_activo(cliente, admin_a, docente_a):
    entrar(cliente, admin_a)
    respuesta = cliente.enviar(reverse("personas:invitar"), {"email": docente_a.email, "rol": "docente"})
    assert "ya es parte activa de tu colegio" in respuesta.content.decode()
    assert not mail.outbox


def test_reinvitar_a_un_miembro_desactivado_lo_reactiva(cliente, otro_cliente, admin_a, docente_a, colegio_a):
    Membresia.objects.filter(usuario=docente_a).update(activa=False)
    entrar(cliente, admin_a)
    url = reverse("cuentas:invitacion", args=[_invitar(cliente, docente_a.email, rol="admin_colegio")])
    otro_cliente.enviar(url, {"clave": CLAVE})
    membresia = Membresia.objects.get(usuario=docente_a, colegio=colegio_a)
    assert membresia.activa and membresia.rol == Membresia.Rol.ADMIN_COLEGIO


def test_invitada_como_admin_debe_configurar_mfa_al_entrar(cliente, otro_cliente, admin_a):
    entrar(cliente, admin_a)
    url = reverse("cuentas:invitacion", args=[_invitar(cliente, rol="admin_colegio")])
    otro_cliente.enviar(url, {"nombre": "Nueva Admin", "clave1": CLAVE_NUEVA, "clave2": CLAVE_NUEVA})
    respuesta = otro_cliente.get("/")
    assert respuesta.status_code == 302 and respuesta.url == reverse("cuentas:configurar_mfa")


def test_operador_invita_a_la_primera_administradora(cliente, operador, colegio_b):
    entrar(cliente, operador)
    url = reverse("admin:colegios_colegio_invitar", args=[colegio_b.pk])
    assert cliente.get(url).status_code == 200
    respuesta = cliente.enviar(url, {"email": "primera.admin@ejemplo.cl"})
    assert respuesta.status_code == 302
    (invitacion,) = _invitaciones(colegio_b)
    assert invitacion.rol == Membresia.Rol.ADMIN_COLEGIO and invitacion.creada_por == operador
    assert mail.outbox[-1].to == ["primera.admin@ejemplo.cl"]


def test_el_operador_no_crea_cuentas_ni_fija_claves(cliente, operador, admin_a):
    entrar(cliente, operador)
    assert cliente.get(reverse("admin:cuentas_usuario_add")).status_code == 403
    respuesta = cliente.get(f"/{settings.ADMIN_URL}/cuentas/usuario/{admin_a.pk}/password/")
    assert respuesta.status_code in (302, 404)
    html = cliente.get(reverse("admin:cuentas_usuario_change", args=[admin_a.pk])).content.decode()
    assert 'name="password' not in html and "/password/" not in html.replace("password_change", "")
