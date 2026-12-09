"""URLs de la aplicación direccion."""

from django.urls import path

from . import views

app_name = "direccion"

urlpatterns = [
    path("", views.panel_direccion, name="panel"),
    path("instrucciones/emitir/", views.emitir_instruccion, name="emitir_instruccion"),
    path("asignar-recurso/", views.asignar_recurso, name="asignar_recurso"),
    path("reportes/", views.reportes_estadisticos, name="reportes"),
]
