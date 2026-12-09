"""URLs de la aplicación alertas."""

from django.urls import path

from . import views

app_name = "alertas"

urlpatterns = [
    path("", views.lista_alertas, name="lista"),
    path(
        "<int:no_alerta>/<int:id_expediente>/revalorar/",
        views.revalorar_alerta,
        name="revalorar",
    ),
]
