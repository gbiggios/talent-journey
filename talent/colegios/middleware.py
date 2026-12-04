from django.conf import settings
from django.shortcuts import redirect

from .contexto import fijar_colegio, restablecer_colegio
from .models import Membresia

CLAVE_SESION = "colegio_activo"


class ColegioActivoMiddleware:
    """Fija el colegio activo de cada petición a partir de una membresía vigente (plan §4).

    El colegio activo nunca sale de un parámetro del cliente: la sesión guarda el ID elegido y se revalida en
    cada petición contra las membresías vigentes. Si deja de ser válido (membresía desactivada, colegio
    suspendido), se olvida y se vuelve a elegir.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.prefijos_exentos = (
            settings.STATIC_URL if settings.STATIC_URL.startswith("/") else f"/{settings.STATIC_URL}",
            f"/{settings.ADMIN_URL}/",
            "/entrar/",
            "/salir/",
            "/elegir-colegio/",
            # Cuenta propia (MFA, clave) e invitaciones no dependen de un colegio activo; el operador, que no
            # pertenece a ninguno, configura aquí su verificación en dos pasos.
            "/cuenta/",
            "/invitacion/",
            "/clave/recuperar/",
        )

    def __call__(self, request):
        request.colegio = None
        request.membresia = None
        token = None
        try:
            if request.user.is_authenticated:
                membresia = self._resolver(request)
                if membresia is not None:
                    request.membresia = membresia
                    request.colegio = membresia.colegio
                    token = fijar_colegio(membresia.colegio)
                elif not request.path.startswith(self.prefijos_exentos):
                    return redirect("colegios:elegir")
            return self.get_response(request)
        finally:
            if token is not None:
                restablecer_colegio(token)

    def _resolver(self, request):
        vigentes = Membresia.objects.vigentes().filter(usuario=request.user).select_related("colegio")
        elegido = request.session.get(CLAVE_SESION)
        if elegido:
            membresia = vigentes.filter(colegio_id=elegido).first()
            if membresia is not None:
                return membresia
            request.session.pop(CLAVE_SESION, None)
        # Con una sola membresía vigente no hay nada que elegir.
        unicas = list(vigentes[:2])
        if len(unicas) == 1:
            request.session[CLAVE_SESION] = str(unicas[0].colegio_id)
            return unicas[0]
        return None
