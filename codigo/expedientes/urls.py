"""URLs de la aplicación expedientes."""

from django.urls import path

from . import views

app_name = "expedientes"

urlpatterns = [
    path("", views.lista_expedientes, name="lista"),
]
