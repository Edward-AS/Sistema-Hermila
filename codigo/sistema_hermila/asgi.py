"""Configuración ASGI para el Sistema Hermila."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sistema_hermila.settings")

application = get_asgi_application()
