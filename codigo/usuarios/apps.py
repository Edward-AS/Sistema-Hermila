"""Configuración de la aplicación usuarios (Seguridad, Autenticación y Roles)."""

from django.apps import AppConfig


class UsuariosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "usuarios"
    verbose_name = "Usuarios y Seguridad"
