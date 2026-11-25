"""Configuración de la aplicación canalizaciones (Gestión de canalizaciones externas)."""

from django.apps import AppConfig


class CanalizacionesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "canalizaciones"
    verbose_name = "Canalizaciones Externas"
