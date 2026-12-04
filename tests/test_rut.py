"""RUT: normalización y dígito verificador (FR-007)."""

import pytest

from talent.core import rut


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("12.345.678-5", "12345678-5"),
        ("12345678-5", "12345678-5"),
        (" 123456785 ", "12345678-5"),
        ("7.654.321-6", "7654321-6"),
        ("22.222.222-2", "22222222-2"),
        ("10.000.013-k", "10000013-K"),
    ],
)
def test_normaliza_formatos_validos(entrada, esperado):
    assert rut.normalizar(entrada) == esperado


@pytest.mark.parametrize("entrada", ["12.345.678-4", "abc", "", "123-", "12345678-X"])
def test_rechaza_invalidos(entrada):
    with pytest.raises(rut.RutInvalido):
        rut.normalizar(entrada)


def test_formatear():
    assert rut.formatear("12345678-5") == "12.345.678-5"
    assert rut.formatear("7654321-6") == "7.654.321-6"
