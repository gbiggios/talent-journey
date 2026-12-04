from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "cuentas"

urlpatterns = [
    path("entrar/", views.EntrarView.as_view(), name="entrar"),
    path("salir/", views.SalirView.as_view(), name="salir"),
    path("invitacion/<str:token>/", views.invitacion, name="invitacion"),
    path("cuenta/", views.cuenta, name="cuenta"),
    path("cuenta/clave/", views.CambiarClaveView.as_view(), name="cambiar_clave"),
    path("cuenta/verificacion/", views.verificar_mfa, name="verificar_mfa"),
    path("cuenta/verificacion/configurar/", views.configurar_mfa, name="configurar_mfa"),
    # Fuera de /cuenta/verificacion/: estas exigen haber pasado el segundo paso.
    path("cuenta/seguridad/desactivar-mfa/", views.desactivar_mfa, name="desactivar_mfa"),
    path("cuenta/seguridad/codigos/", views.regenerar_codigos, name="regenerar_codigos"),
    path("clave/recuperar/", views.RecuperarClaveView.as_view(), name="recuperar"),
    path(
        "clave/recuperar/enviado/",
        auth_views.PasswordResetDoneView.as_view(template_name="cuentas/clave_recuperar_enviado.html"),
        name="recuperar_enviado",
    ),
    path(
        "clave/recuperar/<uidb64>/<token>/",
        views.RecuperarClaveConfirmarView.as_view(),
        name="recuperar_confirmar",
    ),
    path(
        "clave/recuperar/listo/",
        auth_views.PasswordResetCompleteView.as_view(template_name="cuentas/clave_recuperar_listo.html"),
        name="recuperar_listo",
    ),
]
