#!/usr/bin/env python
"""Administrador de línea de comandos del Sistema Hermila (Django)."""
import os
import sys


def main():
    """Ejecuta tareas de administración del proyecto."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sistema_hermila.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "No se pudo importar Django. ¿Está instalado y disponible en el entorno?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
