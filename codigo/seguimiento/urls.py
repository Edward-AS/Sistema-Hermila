"""URLs de la aplicación seguimiento."""

from django.urls import path

from . import views

app_name = "seguimiento"

urlpatterns = [
    path("", views.lista_atenciones, name="lista"),
]
