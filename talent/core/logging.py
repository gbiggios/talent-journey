import logging
import re

# Correos y RUT chilenos (con o sin puntos). Red de seguridad: el código no debe loguear datos personales,
# pero si alguno se cuela, no llega a los registros (plan §7).
_CORREO = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_RUT = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b")


def enmascarar(texto):
    return _RUT.sub("[rut]", _CORREO.sub("[correo]", texto))


class FiltroDatosPersonales(logging.Filter):
    def filter(self, record):
        mensaje = record.getMessage()
        limpio = enmascarar(mensaje)
        if limpio != mensaje:
            record.msg = limpio
            record.args = None
        return True
