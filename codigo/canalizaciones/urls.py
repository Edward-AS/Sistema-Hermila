"""URLs de la aplicación canalizaciones."""

from django.urls import path

from . import views

app_name = "canalizaciones"

urlpatterns = [
    path("", views.lista_canalizaciones, name="lista"),
]
