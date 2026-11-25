"""Configuración de la aplicación seguimiento (Seguimiento de atención y proceso del caso)."""

from django.apps import AppConfig


class SeguimientoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "seguimiento"
    verbose_name = "Seguimiento de Atención"
