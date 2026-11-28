"""
Configuración de Django para el Sistema Hermila (IMM).

Conecta a la base de datos MySQL 8.4.11 sistema_hermila YA EXISTENTE sin alterar
ni destruir tablas, restricciones CHECK, dominios ENUM ni triggers.
Todos los modelos se declaran con managed = False (tablas no administradas).
"""

from pathlib import Path
import os

# Registro de PyMySQL como cliente MySQL para Django (puro Python,
# evita la extensión C _mysql de mysqlclient bloqueada en este entorno).
import pymysql  # noqa: E402
pymysql.install_as_MySQLdb()

# ---------------------------------------------------------------------------
# Rutas base
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Seguridad (desarrollo - ajustar en producción)
# ---------------------------------------------------------------------------
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-hermila-dev-cambiar-en-produccion",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# ---------------------------------------------------------------------------
# Aplicaciones instaladas
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Aplicaciones modulares por dominio funcional (Sistema Hermila)
    "usuarios",          # Seguridad, Autenticación y Roles (RF-07, RF-14, RF-15, RF-18, RF-19)
    "expedientes",       # Gestión y apertura de expedientes (RF-01, RF-02, RF-03, RF-04, RF-05, RF-06, RF-08)
    "seguimiento",       # Seguimiento de atención (RF-04)
    "canalizaciones",    # Gestión de canalizaciones (RF-09)
    "alertas",           # Alertas de riesgo y casos pendientes (RF-10, RF-17)
    "direccion",         # Dirección / Coordinación (RF-11, RF-12)
    "accesos_excepcionales",  # Solicitud de acceso excepcional (RF-15)
]

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Control de inactividad de 45 minutos (SEG-06 / RF-19)
    "sistema_hermila.middleware.inactividad.InactividadSesionMiddleware",
    # Filtrado de visibilidad por área (RF-07)
    "sistema_hermila.middleware.visibilidad.VisibilidadPorAreaMiddleware",
]

ROOT_URLCONF = "sistema_hermila.urls"

# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "usuarios.context_processors.usuario_sesion",
            ],
        },
    },
]

WSGI_APPLICATION = "sistema_hermila.wsgi.application"
ASGI_APPLICATION = "sistema_hermila.asgi.application"

# ---------------------------------------------------------------------------
# Base de datos: MySQL 8.4.11 sistema_hermila (ya existente)
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ.get("DB_NAME", "sistema_hermila"),
        "USER": os.environ.get("DB_USER", "root_sh"),
        "PASSWORD": os.environ.get("DB_PASSWORD", "pass123"),
        "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("DB_PORT", "3306"),
        "OPTIONS": {
            "charset": "utf8mb4",
            "sql_mode": "STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION",
        },
        # Conexión persistente para reducir overhead en red local del IMM
        "CONN_MAX_AGE": 600,
    }
}

# ---------------------------------------------------------------------------
# Modelo de usuario personalizado (tabla Usuario ya existente)
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "usuarios.Usuario"

# Backend de autenticación personalizado (verifica SHA2-256 contra la tabla Usuario)
AUTHENTICATION_BACKENDS = [
    "usuarios.backends.SHA256Backend",
]

# ---------------------------------------------------------------------------
# Validación de contraseñas (Django). Se usa SHA2-256 personalizado en
# usuarios.backends; estos validadores aplican en formularios de cambio.
# ---------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# ---------------------------------------------------------------------------
# Internacionalización
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "es-mx"
TIME_ZONE = "America/Mexico_City"
USE_I18N = True
USE_TZ = False  # La base de datos almacena DATETIME/DATE sin zona horaria

# ---------------------------------------------------------------------------
# Archivos estáticos y media
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Sesiones
# ---------------------------------------------------------------------------
SESSION_COOKIE_AGE = 2700  # 45 minutos de inactividad (SEG-06 / RF-19)
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_SAVE_EVERY_REQUEST = True

# Umbral de inactividad para cierre automático de sesión (SEG-06 / RF-19)
INACTIVIDAD_MAX_MINUTOS = 45

# ---------------------------------------------------------------------------
# Roles / áreas del Instituto (catálogo del ENUM tipo_area de Usuario)
# ---------------------------------------------------------------------------
AREAS_VALIDAS = [
    "Recepción",
    "Trabajo Social",
    "Psicología",
    "Asesoría Jurídica",
    "Personal de canalizaciones",
    "Dirección",
]

# Áreas que pueden registrar seguimiento de atención (no Recepción)
AREAS_SEGUIMIENTO = [
    "Trabajo Social",
    "Psicología",
    "Asesoría Jurídica",
    "Personal de canalizaciones",
    "Dirección",
]

# Áreas que pueden crear solicitud inicial de canalización (solo Trabajo Social)
AREA_TRABAJO_SOCIAL = "Trabajo Social"

# Área que puede registrar seguimiento de canalización (Personal de canalizaciones)
AREA_CANALIZACIONES = "Personal de canalizaciones"

# Área que puede cerrar expedientes / acciones especiales (Dirección)
AREA_DIRECCION = "Dirección"

# Área que NO puede resolver alertas (Recepción, por RN-38)
AREA_RECEPCION = "Recepción"

# ---------------------------------------------------------------------------
# Campo de identificación del usuario para autenticación
# ---------------------------------------------------------------------------

LOGIN_URL = "usuarios:login"
LOGIN_REDIRECT_URL = "usuarios:dashboard"
LOGOUT_REDIRECT_URL = "usuarios:login"

# ---------------------------------------------------------------------------
# Campo de identificación del usuario para autenticación
# ---------------------------------------------------------------------------
# Nota: El campo email de la tabla Usuario se usa como identificador de acceso
# (usuario o correo). No existe campo username separado en el esquema SQL.
