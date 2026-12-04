from django.urls import path

from . import views

app_name = "salas"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("nueva/", views.nueva, name="nueva"),
    path("<uuid:pk>/editar/", views.editar, name="editar"),
    path("<uuid:pk>/desactivar/", views.desactivar, name="desactivar"),
    path("<uuid:pk>/reactivar/", views.reactivar, name="reactivar"),
]
