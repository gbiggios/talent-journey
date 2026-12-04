"""FR-024 · Los registros internos no guardan datos personales (plan §7)."""

import logging

from talent.core.logging import FiltroDatosPersonales, enmascarar


def test_enmascara_correos_y_rut():
    texto = "login de ana.perez@ejemplo.cl con RUT 12.345.678-K y 9876543-1"
    assert enmascarar(texto) == "login de [correo] con RUT [rut] y [rut]"


def test_el_filtro_limpia_el_mensaje_formateado():
    registro = logging.LogRecord("x", logging.INFO, __file__, 1, "usuario %s", ("ana@ejemplo.cl",), None)
    assert FiltroDatosPersonales().filter(registro) is True
    assert registro.getMessage() == "usuario [correo]"


def test_el_filtro_no_toca_mensajes_sin_datos_personales():
    registro = logging.LogRecord("x", logging.INFO, __file__, 1, "sala %s creada", ("3f2a",), None)
    FiltroDatosPersonales().filter(registro)
    assert registro.args == ("3f2a",)
