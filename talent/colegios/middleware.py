from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento

from .contexto import fijar_colegio, restablecer_colegio
from .contrato import aceptado
from .models import AccesoSoporte, Colegio, Membresia

CLAVE_SESION = "colegio_activo"
CLAVE_SOPORTE = "soporte"
# En soporte no se descarga nada (spec 009, R2); las escrituras se rechazan por método.
VISTAS_SIN_SOPORTE = {
    "reportes:exportar_general",
    "reportes:exportar_taller",
    "reportes:exportar_alertas",
    "privacidad:datos",
    "privacidad:exporte",
}
METODOS_LECTURA = {"GET", "HEAD", "OPTIONS"}


class ColegioActivoMiddleware:
    """Fija el colegio activo de cada petición a partir de una membresía vigente (plan §4).

    El colegio activo nunca sale de un parámetro del cliente: la sesión guarda el ID elegido y se revalida en
    cada petición contra las membresías vigentes. Si deja de ser válido (membresía desactivada, colegio
    suspendido), se olvida y se vuelve a elegir.

    Además (spec 009):
    - mientras el colegio no acepte la versión vigente del contrato, todo lo del colegio lleva a `/contrato/`;
    - el operador en modo soporte entra con una membresía sintética de administradora, de solo lectura y
      auditada página por página.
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
        self.sin_contrato = (*self.prefijos_exentos, "/contrato/", "/soporte/")

    def __call__(self, request):
        request.colegio = None
        request.membresia = None
        request.soporte = None
        token = None
        try:
            if request.user.is_authenticated:
                request.soporte = self._soporte(request)
                membresia = self._sintetica(request) if request.soporte else self._resolver(request)
                if membresia is not None:
                    request.membresia = membresia
                    request.colegio = membresia.colegio
                    token = fijar_colegio(membresia.colegio)
                    if (
                        not request.soporte
                        and not aceptado(membresia.colegio)
                        and not request.path.startswith(self.sin_contrato)
                    ):
                        return redirect("colegios:contrato")
                elif not request.path.startswith(self.prefijos_exentos):
                    return redirect("colegios:elegir")
            return self.get_response(request)
        finally:
            if token is not None:
                restablecer_colegio(token)

    def process_view(self, request, view_func, view_args, view_kwargs):
        """En soporte: solo lectura, sin exportes, y cada página queda en la auditoría del colegio."""
        if not getattr(request, "soporte", None) or request.path.startswith(self.prefijos_exentos):
            return None
        ruta = request.resolver_match.view_name if request.resolver_match else ""
        if ruta == "colegios:terminar_soporte":
            return None
        if request.method not in METODOS_LECTURA or ruta in VISTAS_SIN_SOPORTE:
            registrar_evento(
                Evento.Accion.SOPORTE_DENEGADO,
                request=request,
                recurso=request.soporte,
                resultado=Evento.Resultado.DENEGADO,
                detalle={"ruta": ruta, "metodo": request.method},
            )
            raise PermissionDenied
        registrar_evento(
            Evento.Accion.SOPORTE_PAGINA, request=request, recurso=request.soporte, detalle={"ruta": ruta}
        )
        return None

    def _soporte(self, request):
        """El acceso de soporte vigente del operador; si venció, se cierra y se audita."""
        elegido = request.session.get(CLAVE_SOPORTE)
        if not elegido or not request.user.is_staff:
            return None
        acceso = (
            AccesoSoporte.objects.filter(pk=elegido, operador=request.user, cerrado_en__isnull=True)
            .select_related("colegio")
            .first()
        )
        vigente = acceso is not None and acceso.colegio.estado == Colegio.Estado.ACTIVO
        if vigente and acceso.fin > timezone.now():
            return acceso
        request.session.pop(CLAVE_SOPORTE, None)
        if acceso is not None:
            acceso.cerrado_en = min(acceso.fin, timezone.now())
            acceso.save(update_fields=["cerrado_en"])
            registrar_evento(
                Evento.Accion.SOPORTE_TERMINADO,
                actor=request.user,
                colegio=acceso.colegio,
                recurso=acceso,
                detalle={"vencido": True},
            )
        return None

    def _sintetica(self, request):
        # Sin guardar: no aparece en "Personas" ni deja rastro fuera de la auditoría del soporte.
        return Membresia(
            usuario=request.user, colegio=request.soporte.colegio, rol=Membresia.Rol.ADMIN_COLEGIO
        )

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
