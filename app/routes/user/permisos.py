from flask import abort
from flask_login import current_user

from ...models import Taller


def taller_del_docente_or_403(taller_id):
    """Devuelve el taller si pertenece al docente actual; si no, 403 (o 404 si no existe)."""
    taller = Taller.query.get_or_404(taller_id)
    if current_user.id_docente is None or taller.id_docente != current_user.id_docente:
        abort(403)
    return taller
