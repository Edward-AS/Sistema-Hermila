"""Configuración de la aplicación accesos_excepcionales (Solicitud de acceso excepcional)."""

from django.apps import AppConfig


class AccesosExcepcionalesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accesos_excepcionales"
    verbose_name = "Accesos Excepcionales (RF-15)"
