"""US2 · Verificación en dos pasos (FR-007–FR-011)."""

import re
import time

import pytest
from django.conf import settings
from django.db import connection
from django.urls import reverse

from talent.auditoria.models import Evento
from talent.cuentas import mfa
from talent.cuentas.models import CodigoRecuperacion, DispositivoTOTP

from .conftest import activar_mfa, entrar

PANEL_PLATAFORMA = f"/{settings.ADMIN_URL}/"


def _codigo_siguiente_paso(totp):
    """Código del paso siguiente (dentro de la tolerancia de ±1), distinto al del paso actual."""
    return totp.at(int(time.time()) + mfa.PASO_SEGUNDOS)


def _secreto_mostrado(html):
    return re.search(r'<code class="clave-mfa">([^<]+)</code>', html).group(1).replace(" ", "")


# --- Obligatoria ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("url", ["/", "/salas/", "/personas/", "/cuenta/"])
def test_admin_sin_verificacion_solo_puede_configurarla(cliente, admin_a, url):
    entrar(cliente, admin_a, verificado=False)
    respuesta = cliente.get(url)
    assert respuesta.status_code == 302
    assert respuesta.url == reverse("cuentas:configurar_mfa")


def test_admin_con_dispositivo_debe_verificar_cada_sesion(cliente, admin_a):
    activar_mfa(admin_a)
    entrar(cliente, admin_a, verificado=False)
    respuesta = cliente.get("/salas/")
    assert respuesta.status_code == 302
    assert respuesta.url.startswith(reverse("cuentas:verificar_mfa"))


def test_htmx_recibe_hx_redirect(cliente, admin_a, sala_a):
    entrar(cliente, admin_a, verificado=False)
    respuesta = cliente.enviar(reverse("salas:desactivar", kwargs={"pk": sala_a.pk}), HTTP_HX_REQUEST="true")
    assert respuesta.headers["HX-Redirect"] == reverse("cuentas:configurar_mfa")


def test_el_operador_tambien_la_necesita_para_el_panel(cliente, operador):
    entrar(cliente, operador, verificado=False)
    respuesta = cliente.get(PANEL_PLATAFORMA)
    assert respuesta.status_code == 302 and respuesta.url == reverse("cuentas:configurar_mfa")
    # y puede configurarla aunque no pertenezca a ningún colegio
    assert cliente.get(reverse("cuentas:configurar_mfa")).status_code == 200


def test_la_docente_no_la_necesita(cliente, docente_a):
    entrar(cliente, docente_a, verificado=False)
    assert cliente.get("/").status_code == 200


# --- Configurar -------------------------------------------------------------------------------------------


def test_configurar_con_codigo_correcto_activa_y_entrega_codigos(cliente, admin_a):
    entrar(cliente, admin_a, verificado=False)
    html = cliente.get(reverse("cuentas:configurar_mfa")).content.decode()
    assert "<svg" in html and " style=" not in html  # QR en línea compatible con la CSP
    totp = __import__("pyotp").TOTP(_secreto_mostrado(html))

    respuesta = cliente.enviar(reverse("cuentas:configurar_mfa"), {"codigo": totp.now()})
    codigos = re.findall(r"<code>([a-z0-9]{4}-[a-z0-9]{4})</code>", respuesta.content.decode())
    assert len(codigos) == 10
    assert DispositivoTOTP.objects.get(usuario=admin_a).confirmado
    assert cliente.get("/salas/").status_code == 200  # la sesión quedó verificada
    assert Evento.objects.filter(accion=Evento.Accion.MFA_ACTIVADO, actor=admin_a).exists()


def test_configurar_con_codigo_incorrecto(cliente, admin_a):
    entrar(cliente, admin_a, verificado=False)
    cliente.get(reverse("cuentas:configurar_mfa"))
    respuesta = cliente.enviar(reverse("cuentas:configurar_mfa"), {"codigo": "000000"})
    assert "El código no es correcto" in respuesta.content.decode()
    assert not DispositivoTOTP.objects.get(usuario=admin_a).confirmado
    assert Evento.objects.filter(accion=Evento.Accion.MFA_FALLIDO).exists()


def test_no_se_puede_reemplazar_un_dispositivo_confirmado_sin_verificar(cliente, admin_a):
    activar_mfa(admin_a)
    entrar(cliente, admin_a, verificado=False)
    respuesta = cliente.get(reverse("cuentas:configurar_mfa"))
    assert respuesta.status_code == 302 and respuesta.url == reverse("cuentas:verificar_mfa")


def test_el_secreto_se_guarda_cifrado(admin_a):
    totp = activar_mfa(admin_a)
    with connection.cursor() as cur:
        cur.execute("SELECT secreto FROM cuentas_dispositivototp WHERE usuario_id = %s", [admin_a.pk])
        guardado = cur.fetchone()[0]
    assert totp.secret not in guardado
    assert DispositivoTOTP.objects.get(usuario=admin_a).secreto == totp.secret


# --- Verificar --------------------------------------------------------------------------------------------


def test_verificar_con_codigo_correcto_y_volver_a_next(cliente, admin_a):
    totp = activar_mfa(admin_a)
    entrar(cliente, admin_a, verificado=False)
    url = f"{reverse('cuentas:verificar_mfa')}?next=/salas/"
    respuesta = cliente.enviar(url, {"codigo": totp.now(), "next": "/salas/"})
    assert respuesta.status_code == 302 and respuesta.url == "/salas/"
    assert Evento.objects.filter(accion=Evento.Accion.MFA_VERIFICADO, actor=admin_a).exists()


def test_next_externo_se_ignora(cliente, admin_a):
    totp = activar_mfa(admin_a)
    entrar(cliente, admin_a, verificado=False)
    respuesta = cliente.enviar(
        reverse("cuentas:verificar_mfa"), {"codigo": totp.now(), "next": "https://malicioso.ejemplo.com/"}
    )
    assert respuesta.url == reverse("colegios:panel")


def test_un_codigo_no_se_puede_reutilizar(cliente, otro_cliente, admin_a):
    totp = activar_mfa(admin_a)
    codigo = totp.now()
    entrar(cliente, admin_a, verificado=False)
    assert cliente.enviar(reverse("cuentas:verificar_mfa"), {"codigo": codigo}).status_code == 302
    entrar(otro_cliente, admin_a, verificado=False)
    respuesta = otro_cliente.enviar(reverse("cuentas:verificar_mfa"), {"codigo": codigo})
    assert "no es correcto o ya se usó" in respuesta.content.decode()


def test_tolera_un_paso_de_desfase(cliente, admin_a):
    totp = activar_mfa(admin_a)
    entrar(cliente, admin_a, verificado=False)
    respuesta = cliente.enviar(reverse("cuentas:verificar_mfa"), {"codigo": _codigo_siguiente_paso(totp)})
    assert respuesta.status_code == 302


def test_cinco_fallos_bloquean_el_segundo_paso(cliente, admin_a):
    totp = activar_mfa(admin_a)
    entrar(cliente, admin_a, verificado=False)
    for _ in range(settings.MFA_MAX_FALLOS):
        cliente.enviar(reverse("cuentas:verificar_mfa"), {"codigo": "000000"})
    respuesta = cliente.enviar(reverse("cuentas:verificar_mfa"), {"codigo": totp.now()})
    assert "Demasiados códigos incorrectos" in respuesta.content.decode()
    assert cliente.get("/salas/").status_code == 302


def test_codigo_de_recuperacion_sirve_una_vez(cliente, otro_cliente, admin_a, rf):
    activar_mfa(admin_a)
    request = rf.get("/")
    request.user = admin_a
    codigos = mfa.generar_codigos(request, admin_a)

    entrar(cliente, admin_a, verificado=False)
    assert cliente.enviar(reverse("cuentas:verificar_mfa"), {"codigo": codigos[0].upper()}).status_code == 302
    entrar(otro_cliente, admin_a, verificado=False)
    respuesta = otro_cliente.enviar(reverse("cuentas:verificar_mfa"), {"codigo": codigos[0]})
    assert "no es correcto o ya se usó" in respuesta.content.decode()
    assert Evento.objects.filter(accion=Evento.Accion.CODIGO_RECUPERACION_USADO).count() == 1


def test_los_codigos_se_guardan_solo_como_hash(admin_a, rf):
    request = rf.get("/")
    request.user = admin_a
    codigos = mfa.generar_codigos(request, admin_a)
    hashes = set(CodigoRecuperacion.objects.values_list("codigo_hash", flat=True))
    assert len(hashes) == 10
    assert not any(c in h or c.replace("-", "") in h for c in codigos for h in hashes)


# --- Docente: opcional ------------------------------------------------------------------------------------


def test_docente_puede_activarla_y_desactivarla(cliente, docente_a):
    entrar(cliente, docente_a)
    html = cliente.get(reverse("cuentas:configurar_mfa")).content.decode()
    totp = __import__("pyotp").TOTP(_secreto_mostrado(html))
    cliente.enviar(reverse("cuentas:configurar_mfa"), {"codigo": totp.now()})
    assert mfa.dispositivo_confirmado(docente_a)

    respuesta = cliente.enviar(reverse("cuentas:desactivar_mfa"), follow=True)
    assert "Desactivaste la verificación en dos pasos." in respuesta.content.decode()
    assert mfa.dispositivo_confirmado(docente_a) is None
    assert Evento.objects.filter(accion=Evento.Accion.MFA_DESACTIVADO, actor=docente_a).exists()


def test_docente_con_mfa_activo_debe_verificar(cliente, docente_a):
    activar_mfa(docente_a)
    entrar(cliente, docente_a, verificado=False)
    assert cliente.get("/").status_code == 302


def test_no_se_puede_desactivar_sin_haber_verificado(cliente, docente_a):
    activar_mfa(docente_a)
    entrar(cliente, docente_a, verificado=False)
    respuesta = cliente.enviar(reverse("cuentas:desactivar_mfa"))
    assert respuesta.status_code == 302 and respuesta.url.startswith(reverse("cuentas:verificar_mfa"))
    assert mfa.dispositivo_confirmado(docente_a) is not None


def test_la_admin_no_puede_desactivarla(cliente, admin_a):
    entrar(cliente, admin_a)
    respuesta = cliente.enviar(reverse("cuentas:desactivar_mfa"), follow=True)
    assert "es obligatoria para tu cuenta" in respuesta.content.decode()
    assert mfa.dispositivo_confirmado(admin_a) is not None


def test_regenerar_codigos_invalida_los_anteriores(cliente, admin_a, rf):
    request = rf.get("/")
    request.user = admin_a
    entrar(cliente, admin_a)
    viejos = mfa.generar_codigos(request, admin_a)
    respuesta = cliente.enviar(reverse("cuentas:regenerar_codigos"))
    nuevos = re.findall(r"<code>([a-z0-9]{4}-[a-z0-9]{4})</code>", respuesta.content.decode())
    assert len(nuevos) == 10 and not set(viejos) & set(nuevos)


def test_operador_restablece_la_verificacion(cliente, otro_cliente, admin_a, operador):
    activar_mfa(admin_a)
    entrar(otro_cliente, admin_a)  # sesión abierta de la admin
    entrar(cliente, operador)
    url = reverse("admin:cuentas_usuario_changelist")
    respuesta = cliente.enviar(url, {"action": "restablecer_verificacion", "_selected_action": [admin_a.pk]})
    assert respuesta.status_code == 302
    assert mfa.dispositivo_confirmado(admin_a) is None
    assert otro_cliente.get("/").url == reverse("cuentas:entrar") + "?next=/"  # sesión cerrada
    assert Evento.objects.filter(accion=Evento.Accion.MFA_RESTABLECIDO, recurso_id=str(admin_a.pk)).exists()


def test_el_menu_se_oculta_mientras_falta_el_segundo_paso(cliente, admin_a):
    entrar(cliente, admin_a, verificado=False)
    html = cliente.get(reverse("cuentas:configurar_mfa")).content.decode()
    assert reverse("salas:lista") not in html and reverse("personas:lista") not in html
    assert reverse("cuentas:salir") in html  # se puede salir desde la propia página
