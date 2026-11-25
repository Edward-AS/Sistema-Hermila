"""
Backend de autenticación personalizado.

Autentica contra la tabla Usuario ya existente, verificando SHA2-256 de la
contraseña contra el campo password y exigiendo estado_cuenta = 'Activa'
(RF-19, RN-41, RN-42).
"""
from django.contrib.auth.backends import BaseBackend

from .models import Usuario


class SHA256Backend(BaseBackend):
    """Autentica por email (usuario/correo) y contraseña SHA2-256."""

    def authenticate(self, request, username=None, password=None):
        if username is None or password is None:
            return None

        username = (username or "").strip()
        if not username:
            return None

        try:
            user = Usuario.objects.get(email=username)
        except Usuario.DoesNotExist:
            # No revelar si el correo existe o no (evitar enumeración de usuarios).
            return None

        if not user.check_password(password):
            return None

        if user.estado_cuenta != "Activa":
            # Cuenta inactiva/suspendida: acceso denegado (RN-42).
            return None

        return user

    def get_user(self, user_id):
        try:
            return Usuario.objects.get(pk=user_id)
        except Usuario.DoesNotExist:
            return None
