"""URLs de la aplicación direccion."""

from django.urls import path

from . import views

app_name = "direccion"

urlpatterns = [
    path("", views.panel_direccion, name="panel"),
    path("reportes/", views.reportes_estadisticos, name="reportes"),
]
