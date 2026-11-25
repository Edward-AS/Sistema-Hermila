"""Configuración de la aplicación direccion (Dirección / Coordinación)."""

from django.apps import AppConfig


class DireccionConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "direccion"
    verbose_name = "Dirección / Coordinación"
