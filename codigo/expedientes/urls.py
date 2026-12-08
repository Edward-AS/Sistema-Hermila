"""URLs de la aplicación expedientes."""

from django.urls import path

from . import views

app_name = "expedientes"

urlpatterns = [
    path("", views.lista_expedientes, name="lista"),
    path("nuevo/", views.nuevo_expediente, name="nuevo"),
    path("<int:pk>/", views.detalle_expediente, name="detalle"),
    path("buscar-duplicados/", views.buscar_duplicados, name="buscar_duplicados"),
]