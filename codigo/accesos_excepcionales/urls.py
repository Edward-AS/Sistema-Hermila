"""URLs de la aplicación accesos_excepcionales."""

from django.urls import path

from . import views

app_name = "accesos_excepcionales"

urlpatterns = [
    path("", views.lista_solicitudes, name="lista"),
    path("crear/", views.crear_solicitud, name="crear"),
    path("resolver/<int:no_solicitud>/<int:id_expediente>/", views.resolver_solicitud, name="resolver"),
]
