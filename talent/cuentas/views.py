from django.contrib.auth import views as auth_views

from talent.colegios.middleware import CLAVE_SESION

from .forms import EntrarForm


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
