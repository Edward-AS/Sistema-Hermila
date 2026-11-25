"""URLs de la aplicación accesos_excepcionales."""

from django.urls import path

from . import views

app_name = "accesos_excepcionales"

urlpatterns = [
    path("", views.lista_solicitudes, name="lista"),
]
