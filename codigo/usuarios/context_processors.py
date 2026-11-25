"""Procesadores de contexto para templates del módulo usuarios."""

from .models import Usuario


def usuario_sesion(request):
    """Expone el usuario autenticado y su área en todos los templates."""
    contexto = {
        "usuario_sesion": None,
        "area_sesion": None,
        "es_direccion": False,
    }
    if request.user and request.user.is_authenticated:
        usuario = request.user
        contexto["usuario_sesion"] = usuario
        contexto["area_sesion"] = getattr(usuario, "tipo_area", None)
        contexto["es_direccion"] = usuario.tipo_area == "Dirección"
    return contexto
