"""Cifrado de campos (plan §7): cifra, descifra y rota llaves sin perder datos."""

import pytest
from django.core.exceptions import ImproperlyConfigured

from talent.core import cifrado


def test_cifra_y_descifra(settings):
    settings.CIFRADO_LLAVES = [cifrado.nueva_llave()]
    token = cifrado.cifrar("dato sensible")
    assert "dato sensible" not in token
    assert cifrado.descifrar(token) == "dato sensible"


def test_rotacion_la_llave_nueva_cifra_y_la_antigua_sigue_descifrando(settings):
    antigua, nueva = cifrado.nueva_llave(), cifrado.nueva_llave()
    settings.CIFRADO_LLAVES = [antigua]
    token_antiguo = cifrado.cifrar("secreto")
    settings.CIFRADO_LLAVES = [nueva, antigua]
    assert cifrado.descifrar(token_antiguo) == "secreto"
    settings.CIFRADO_LLAVES = [nueva]
    with pytest.raises(cifrado.DatoIlegible):
        cifrado.descifrar(token_antiguo)


def test_llave_invalida_falla_al_configurar(settings):
    settings.CIFRADO_LLAVES = ["no-es-una-llave"]
    with pytest.raises(ImproperlyConfigured):
        cifrado.cifrar("x")
