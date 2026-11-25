"""Configuración de la aplicación expedientes (Gestión y apertura de expedientes)."""

from django.apps import AppConfig


class ExpedientesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "expedientes"
    verbose_name = "Expedientes"
