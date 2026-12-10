from django.urls import path

from . import colegio, views

app_name = "colegios"

urlpatterns = [
    path("", views.panel, name="panel"),
    path("elegir-colegio/", views.elegir, name="elegir"),
    path("contrato/", colegio.contrato, name="contrato"),
    path("configuracion/", colegio.configuracion, name="configuracion"),
    path("actividad/", colegio.actividad, name="actividad"),
    path("soporte/terminar/", colegio.terminar_soporte, name="terminar_soporte"),
]
