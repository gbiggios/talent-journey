"""Lista declarativa de la matriz de aislamiento (research R6).

Toda ruta con un identificador `<uuid:...>` DEBE estar aquí con sus métodos. Si se agrega una ruta nueva y
no se lista, `test_toda_ruta_con_uuid_esta_en_la_matriz` falla.
Cada entrada: nombre de la ruta → (modelo, métodos).
"""

from talent.catalogos.models import Sala

RUTAS_CON_ID = {
    "salas:editar": (Sala, ["GET", "POST"]),
    "salas:desactivar": (Sala, ["POST"]),
    "salas:reactivar": (Sala, ["POST"]),
}

# Apps cuyos modelos son datos de un colegio: todos deben heredar ColegioModel.
APPS_DE_COLEGIO = ["catalogos"]
