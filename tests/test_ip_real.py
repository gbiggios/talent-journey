"""US1 · IP real detrás del proxy de confianza (spec 010, FR-003)."""

from django.urls import reverse

from talent.auditoria.models import Evento

from .conftest import CLAVE


def _entrar_mal(cliente, **cabeceras):
    cliente.enviar(
        reverse("cuentas:entrar"),
        {"username": "admin.a@ejemplo.cl", "password": CLAVE + "-mala"},
        **cabeceras,
    )
    return Evento.objects.filter(accion=Evento.Accion.SESION_FALLIDA).latest("fecha").ip


def test_sin_proxy_configurado_no_se_cree_la_cabecera(cliente, admin_a, settings):
    settings.PROXIES_CONFIABLES = []
    assert _entrar_mal(cliente, HTTP_X_REAL_IP="203.0.113.9") == "127.0.0.1"


def test_desde_el_proxy_de_confianza_se_usa_su_cabecera(cliente, admin_a, settings):
    settings.PROXIES_CONFIABLES = ["127.0.0.1"]
    assert _entrar_mal(cliente, HTTP_X_REAL_IP="203.0.113.9") == "203.0.113.9"


def test_una_cabecera_que_no_es_una_ip_se_ignora(cliente, admin_a, settings):
    """Encontrado en el piloto: X-Real-IP enviada dos veces llegaba como "a,b" y daba error 500."""
    settings.PROXIES_CONFIABLES = ["127.0.0.1"]
    assert _entrar_mal(cliente, HTTP_X_REAL_IP="10.51.79.139,10.51.79.139") == "127.0.0.1"
    assert _entrar_mal(cliente, HTTP_X_REAL_IP="no-es-ip") == "127.0.0.1"


def test_un_cliente_directo_no_puede_suplantarla(cliente, admin_a, settings):
    settings.PROXIES_CONFIABLES = ["10.9.9.9"]  # el proxy es otro equipo: la conexión de 127.0.0.1 no lo es
    assert _entrar_mal(cliente, HTTP_X_REAL_IP="203.0.113.9") == "127.0.0.1"


def test_axes_bloquea_por_la_ip_real(cliente, otro_cliente, admin_a, settings):
    """Cinco intentos desde una IP no bloquean a la cuenta desde otra IP (el bloqueo es por usuario e IP)."""
    settings.PROXIES_CONFIABLES = ["127.0.0.1"]
    for _ in range(5):
        _entrar_mal(cliente, HTTP_X_REAL_IP="203.0.113.9")
    otra = cliente.enviar(
        reverse("cuentas:entrar"),
        {"username": "admin.a@ejemplo.cl", "password": CLAVE},
        HTTP_X_REAL_IP="198.51.100.7",
    )
    assert otra.status_code == 302
    bloqueada = otro_cliente.enviar(
        reverse("cuentas:entrar"),
        {"username": "admin.a@ejemplo.cl", "password": CLAVE},
        HTTP_X_REAL_IP="203.0.113.9",
    )
    assert bloqueada.status_code != 302
