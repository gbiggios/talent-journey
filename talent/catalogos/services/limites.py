"""Límites del plan de cada colegio (D15; spec 009, R4).

Estudiantes activos (no anonimizados) del colegio y talleres activos de cada año. Solo limitan las altas y
reactivaciones; editar o dar de baja nunca se bloquea.
"""

from talent.colegios.contexto import requerir_colegio_actual

from ..models import Estudiante
from .errores import Rechazo


class LimitePlan(Rechazo):
    pass


def _miles(n):
    return f"{n:,}".replace(",", ".")


def estudiantes_activos():
    return Estudiante.objects.filter(activo=True, anonimizado_en__isnull=True).count()


def cupo_estudiantes():
    return max(requerir_colegio_actual().limite_estudiantes - estudiantes_activos(), 0)


def exigir_cupo_estudiantes(cantidad=1):
    colegio = requerir_colegio_actual()
    if cupo_estudiantes() < cantidad:
        raise LimitePlan(
            f"Tu plan permite {_miles(colegio.limite_estudiantes)} estudiantes activos y ya los tienes. "
            "Desactiva a quienes ya no participan o pide ampliar el plan."
        )


def talleres_activos(anio):
    return anio.talleres.filter(activo=True).count()


def cupo_talleres(anio):
    return max(requerir_colegio_actual().limite_talleres - talleres_activos(anio), 0)


def exigir_cupo_talleres(anio, cantidad=1):
    colegio = requerir_colegio_actual()
    if cupo_talleres(anio) < cantidad:
        raise LimitePlan(
            f"Tu plan permite {_miles(colegio.limite_talleres)} talleres activos por año y {anio} ya los "
            "tiene. Desactiva alguno o pide ampliar el plan."
        )


def uso(anio=None):
    colegio = requerir_colegio_actual()
    return {
        "estudiantes": estudiantes_activos(),
        "limite_estudiantes": colegio.limite_estudiantes,
        "talleres": talleres_activos(anio) if anio else 0,
        "limite_talleres": colegio.limite_talleres,
    }
