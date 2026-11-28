"""
Modelo de usuario personalizado mapeado a la tabla Usuario ya existente en MySQL.

managed = False: la tabla y sus restricciones, triggers e índices ya existen
en la base de datos sistema_hermila. Django no debe crear, alterar ni destruir
esta tabla.
"""
import hashlib

from django.contrib.auth.models import AbstractBaseUser, update_last_login
from django.contrib.auth.signals import user_logged_in
from django.db import models
from django.utils import timezone

# Desactiva la actualización automática de last_login al iniciar sesión,
# ya que la tabla Usuario en MySQL controla la sesión con estado_sesion.
user_logged_in.disconnect(update_last_login)

class Usuario(AbstractBaseUser):
    """Superclase de usuario con atributo discriminador tipo_area (RF-18, RF-19).

    Mapeo 1:1 con la tabla Usuario del esquema físico (sistema_hermila.sql).
    """
    last_login = None # Indica a Django que ignore la columna last_login en SQL

    id_usuario = models.AutoField(primary_key=True)
    nombre_empleado = models.CharField(max_length=150)
    email = models.CharField(max_length=150, unique=True)
    password = models.CharField(max_length=255)  # Almacena SHA2-256 hex
    tipo_area = models.CharField(max_length=40)
    estado_cuenta = models.CharField(
        max_length=10, 
        choices=[
            ("Activa", "Activa"),
            ("Inactica", "Inactiva"),
        ],
        default="Activa"
    )
    estado_sesion = models.CharField(
        max_length=10, 
        choices=[
            ("Activa", "Activa"),
            ("Inactica", "Inactiva"),
        ],
        default="Inactiva"
    )
    fecha_hora_mod_estado = models.DateTimeField(default=timezone.now)

    # Identificador de acceso para Django (usuario/correo).
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nombre_empleado", "tipo_area"]

    objects = models.Manager()

    class Meta:
        managed = False
        db_table = "Usuario"
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    # ------------------------------------------------------------------
    # Contraseña: la tabla almacena SHA2-256 hex (no el formato de Django).
    # ------------------------------------------------------------------
    def set_password(self, raw_password):
        """Guarda la contraseña como SHA2-256 hex para coincidir con el esquema SQL."""
        self.password = hashlib.sha256(raw_password.encode("utf-8")).hexdigest()

    def check_password(self, raw_password):
        """Compara SHA2-256 de la contraseña provista con el valor almacenado."""
        if not self.password or not raw_password:
            return False
        return hashlib.sha256(raw_password.encode("utf-8")).hexdigest() == self.password

    def get_session_auth_hash(self):
        """Hash de sesión basado en la contraseña almacenada."""
        if not self.password:
            return ""
        return hashlib.sha256(self.password.encode("utf-8")).hexdigest()

    # ------------------------------------------------------------------
    # Propiedades requeridas por el sistema de autenticación de Django.
    # ------------------------------------------------------------------
    @property
    def is_active(self):
        """Cuenta activa permite iniciar sesión (RF-19, RN-42)."""
        return self.estado_cuenta == "Activa"

    @property
    def is_staff(self):
        """Solo Dirección accede al módulo de administración (RF-18, RN-39)."""
        return self.tipo_area == "Dirección"

    @property
    def is_superuser(self):
        return self.tipo_area == "Dirección"

    def has_perm(self, perm, obj=None):
        return self.is_superuser

    def has_module_perms(self, app_label):
        return self.is_superuser

    def __str__(self):
        return f"{self.nombre_empleado} ({self.email}) - {self.tipo_area}"

    def natural_key(self):
        return (self.email,)
