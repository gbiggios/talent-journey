"""Fixtures compartidos. Todos los datos son sintéticos (FR-027).

El cliente de pruebas valida CSRF de verdad (`enforce_csrf_checks=True`): los POST llevan el token igual
que un navegador, así las pruebas ejercitan los flujos como una persona (constitución, principio VI).
"""

import pyotp
import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from talent.catalogos.models import Sala
from talent.colegios.contexto import en_colegio
from talent.colegios.contrato import CONTRATO_VERSION
from talent.colegios.models import Colegio, Membresia
from talent.cuentas import mfa
from talent.cuentas.models import DispositivoTOTP

CLAVE = "clave-de-prueba-suficientemente-larga"
ADMIN = Membresia.Rol.ADMIN_COLEGIO
DOCENTE = Membresia.Rol.DOCENTE


class ClienteSeguro(Client):
    def __init__(self, **kwargs):
        super().__init__(enforce_csrf_checks=True, **kwargs)

    def token_csrf(self):
        if "csrftoken" not in self.cookies:
            # Cualquier página con formulario deja la cookie CSRF; se siguen las redirecciones hasta una.
            self.get(reverse("cuentas:entrar"), follow=True)
            if "csrftoken" not in self.cookies:
                self.get("/", follow=True)
        return self.cookies["csrftoken"].value

    def enviar(self, url, data=None, **extra):
        """POST con token CSRF válido, como lo haría el navegador."""
        data = dict(data or {})
        data["csrfmiddlewaretoken"] = self.token_csrf()
        return self.post(url, data, **extra)


def crear_usuario(email, nombre="Persona de Prueba", *membresias, **extra):
    usuario = get_user_model().objects.create_user(email=email, nombre=nombre, password=CLAVE, **extra)
    for colegio, rol in membresias:
        Membresia.objects.create(usuario=usuario, colegio=colegio, rol=rol)
    return usuario


def activar_mfa(usuario):
    """Dispositivo TOTP confirmado; devuelve el objeto pyotp para generar códigos en las pruebas."""
    secreto = pyotp.random_base32()
    DispositivoTOTP.objects.update_or_create(
        usuario=usuario, defaults={"secreto": secreto, "confirmado": True}
    )
    return pyotp.TOTP(secreto)


def entrar(cliente, usuario, verificado=True):
    """Inicia sesión. Si la cuenta exige el segundo paso, deja la sesión verificada.

    Con verificado=False la deja sin verificar (para probar el segundo paso).
    """
    cliente.force_login(usuario)
    if verificado and mfa.requiere_segundo_paso(usuario):
        if mfa.dispositivo_confirmado(usuario) is None:
            activar_mfa(usuario)
        sesion = cliente.session
        sesion[mfa.CLAVE_SESION] = str(mfa.dispositivo_confirmado(usuario).pk)
        sesion.save()
    return cliente


def crear_sala(colegio, nombre):
    with en_colegio(colegio):
        return Sala.objects.create(nombre=nombre)


@pytest.fixture
def cliente():
    return ClienteSeguro()


@pytest.fixture
def otro_cliente():
    return ClienteSeguro()


@pytest.fixture
def colegio_a(db):
    return Colegio.objects.create(nombre="Colegio A", contrato_version=CONTRATO_VERSION)


@pytest.fixture
def colegio_b(db):
    return Colegio.objects.create(nombre="Colegio B", contrato_version=CONTRATO_VERSION)


@pytest.fixture
def admin_a(colegio_a):
    return crear_usuario("admin.a@ejemplo.cl", "Admin A", (colegio_a, ADMIN))


@pytest.fixture
def docente_a(colegio_a):
    return crear_usuario("docente.a@ejemplo.cl", "Docente A", (colegio_a, DOCENTE))


@pytest.fixture
def admin_b(colegio_b):
    return crear_usuario("admin.b@ejemplo.cl", "Admin B", (colegio_b, ADMIN))


@pytest.fixture
def multi(colegio_a, colegio_b):
    """Docente en los dos colegios (un monitor que trabaja en ambos)."""
    return crear_usuario("multi@ejemplo.cl", "Multi", (colegio_a, DOCENTE), (colegio_b, DOCENTE))


@pytest.fixture
def operador(db):
    return get_user_model().objects.create_superuser(
        email="operador@ejemplo.cl", nombre="Operador", password=CLAVE
    )


@pytest.fixture
def sala_a(colegio_a):
    return crear_sala(colegio_a, "Gimnasio")
