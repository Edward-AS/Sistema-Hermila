"""Configuración de la aplicación alertas (Alertas de riesgo y casos pendientes)."""

from django.apps import AppConfig


class AlertasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "alertas"
    verbose_name = "Alertas de Riesgo"
