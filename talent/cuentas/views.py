from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from talent.auditoria.models import Evento
from talent.auditoria.services import hmac_identificador, registrar_evento
from talent.colegios.middleware import CLAVE_SESION

from . import invitaciones, mfa
from .forms import AltaInvitadoForm, ClaveInvitadoForm, CodigoForm, EntrarForm, RecuperarClaveForm


class EntrarView(auth_views.LoginView):
    template_name = "cuentas/entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        # Cada inicio de sesión vuelve a elegir colegio si hay más de uno.
        self.request.session.pop(CLAVE_SESION, None)
        return respuesta


class SalirView(auth_views.LogoutView):
    """Cerrar sesión solo por POST (evita el cierre forzado por un enlace, A-24)."""

    http_method_names = ["post", "options"]


def _destino_seguro(request, defecto="colegios:panel"):
    destino = request.POST.get("next") or request.GET.get("next")
    if destino and url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return destino
    return reverse(defecto)


# --- Mi cuenta --------------------------------------------------------------------------------------------


@login_required
def cuenta(request):
    return render(
        request,
        "cuentas/cuenta.html",
        {
            "mfa_activa": mfa.dispositivo_confirmado(request.user) is not None,
            "mfa_obligatoria": mfa.es_obligatoria(request.user),
            "codigos_disponibles": request.user.codigos_recuperacion.filter(usado_en__isnull=True).count(),
        },
    )


class CambiarClaveView(auth_views.PasswordChangeView):
    """Cambia la clave con la actual; mantiene esta sesión y cierra las demás (FR-016)."""

    template_name = "cuentas/clave_cambiar.html"
    success_url = reverse_lazy("cuentas:cuenta")

    def form_valid(self, form):
        respuesta = super().form_valid(form)  # update_session_auth_hash: solo esta sesión sigue válida
        registrar_evento(Evento.Accion.CLAVE_CAMBIADA, request=self.request)
        messages.success(self.request, "Tu contraseña se cambió. Cerramos tus otras sesiones abiertas.")
        return respuesta


# --- Recuperar la clave -----------------------------------------------------------------------------------


class RecuperarClaveView(auth_views.PasswordResetView):
    form_class = RecuperarClaveForm
    template_name = "cuentas/clave_recuperar.html"
    email_template_name = "correos/recuperar_clave.txt"
    subject_template_name = "correos/recuperar_clave_asunto.txt"
    success_url = reverse_lazy("cuentas:recuperar_enviado")

    def form_valid(self, form):
        # Mismo mensaje exista o no la cuenta (FR-014); solo se envía a cuentas activas (Django lo filtra).
        registrar_evento(
            Evento.Accion.CLAVE_RECUPERACION_SOLICITADA,
            request=self.request,
            detalle={"correo_hmac": hmac_identificador(form.cleaned_data["email"])},
        )
        return super().form_valid(form)


class RecuperarClaveConfirmarView(auth_views.PasswordResetConfirmView):
    template_name = "cuentas/clave_nueva.html"
    success_url = reverse_lazy("cuentas:recuperar_listo")

    def form_valid(self, form):
        respuesta = super().form_valid(form)  # la clave nueva invalida todas las sesiones anteriores
        registrar_evento(Evento.Accion.CLAVE_RESTABLECIDA, request=self.request, actor=form.user)
        return respuesta


# --- Verificación en dos pasos ----------------------------------------------------------------------------


@login_required
@require_http_methods(["GET", "POST"])
def configurar_mfa(request):
    if mfa.dispositivo_confirmado(request.user) is not None:
        return redirect("cuentas:cuenta" if mfa.sesion_verificada(request) else "cuentas:verificar_mfa")
    dispositivo = mfa.iniciar_configuracion(request.user)
    form = CodigoForm(request.POST) if request.method == "POST" else CodigoForm()
    if request.method == "POST" and form.is_valid():
        try:
            codigos = mfa.confirmar(request, dispositivo, form.cleaned_data["codigo"])
        except mfa.SegundoPasoBloqueado:
            form.add_error(
                "codigo", "Demasiados códigos incorrectos. Espera 15 minutos e inténtalo de nuevo."
            )
        else:
            if codigos:
                return render(
                    request, "cuentas/mfa_codigos.html", {"codigos": codigos, "recien_activada": True}
                )
            form.add_error(
                "codigo", "El código no es correcto. Revisa la hora de tu teléfono e inténtalo de nuevo."
            )
    secreto = dispositivo.secreto
    return render(
        request,
        "cuentas/mfa_configurar.html",
        {
            "form": form,
            "qr": mfa.qr_svg(dispositivo),
            "secreto": " ".join(secreto[i : i + 4] for i in range(0, len(secreto), 4)),
            "obligatoria": mfa.es_obligatoria(request.user),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def verificar_mfa(request):
    if mfa.dispositivo_confirmado(request.user) is None:
        return redirect("cuentas:configurar_mfa")
    if mfa.sesion_verificada(request):
        return redirect(_destino_seguro(request))
    form = CodigoForm(request.POST) if request.method == "POST" else CodigoForm()
    if request.method == "POST" and form.is_valid():
        try:
            if mfa.verificar(request, form.cleaned_data["codigo"]):
                return redirect(_destino_seguro(request))
            form.add_error("codigo", "El código no es correcto o ya se usó.")
        except mfa.SegundoPasoBloqueado:
            form.add_error(
                "codigo", "Demasiados códigos incorrectos. Espera 15 minutos e inténtalo de nuevo."
            )
    return render(request, "cuentas/mfa_verificar.html", {"form": form, "next": request.GET.get("next", "")})


@login_required
@require_POST
def desactivar_mfa(request):
    try:
        mfa.desactivar(request)
    except PermissionError:
        messages.error(
            request, "La verificación en dos pasos es obligatoria para tu cuenta y no se puede desactivar."
        )
    else:
        messages.success(request, "Desactivaste la verificación en dos pasos.")
    return redirect("cuentas:cuenta")


@login_required
@require_POST
def regenerar_codigos(request):
    if mfa.dispositivo_confirmado(request.user) is None:
        return redirect("cuentas:configurar_mfa")
    codigos = mfa.generar_codigos(request, request.user)
    return render(request, "cuentas/mfa_codigos.html", {"codigos": codigos})


# --- Invitación -------------------------------------------------------------------------------------------


@require_http_methods(["GET", "POST"])
def invitacion(request, token):
    try:
        inv = invitaciones.buscar(request, token)
    except invitaciones.InvitacionInvalida:
        return render(request, "cuentas/invitacion_invalida.html")

    contexto = {"invitacion": inv}
    if request.user.is_authenticated and request.user.email != inv.email:
        return render(request, "cuentas/invitacion_otra_cuenta.html", contexto)

    if request.user.is_authenticated:  # ya está dentro con la cuenta invitada: basta confirmar
        if request.method == "POST":
            return _aceptar(request, token, usuario=request.user)
        return render(request, "cuentas/invitacion_confirmar.html", contexto)

    if invitaciones.tiene_cuenta(inv):  # cuenta existente: confirma su contraseña aquí mismo
        form = ClaveInvitadoForm(request.POST) if request.method == "POST" else ClaveInvitadoForm()
        if request.method == "POST" and form.is_valid():
            usuario = authenticate(request, username=inv.email, password=form.cleaned_data["clave"])
            if usuario is not None:
                return _aceptar(request, token, usuario=usuario)
            form.add_error("clave", "La contraseña no es correcta.")
        return render(request, "cuentas/invitacion_existente.html", {**contexto, "form": form})

    datos = request.POST if request.method == "POST" else None
    form = AltaInvitadoForm(datos, email=inv.email)
    if request.method == "POST" and form.is_valid():
        return _aceptar(request, token, nombre=form.cleaned_data["nombre"], clave=form.cleaned_data["clave1"])
    return render(request, "cuentas/invitacion_alta.html", {**contexto, "form": form})


def _aceptar(request, token, **datos):
    try:
        inv, usuario = invitaciones.aceptar(request, token, **datos)
    except (invitaciones.InvitacionInvalida, invitaciones.CuentaExistente):
        return render(request, "cuentas/invitacion_invalida.html")
    if not request.user.is_authenticated:
        login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
    request.session[CLAVE_SESION] = str(inv.colegio_id)
    messages.success(request, f"¡Bienvenida/o a {inv.colegio.nombre}!")
    return redirect(settings.LOGIN_REDIRECT_URL)
