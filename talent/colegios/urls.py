from django.urls import path

from . import views

app_name = "colegios"

urlpatterns = [
    path("", views.panel, name="panel"),
    path("elegir-colegio/", views.elegir, name="elegir"),
]
