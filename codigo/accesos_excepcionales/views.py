"""Vistas del dominio accesos excepcionales (RF-15)."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import SolicitudAcceso


@login_required
def lista_solicitudes(request):
    """Listado de solicitudes de acceso excepcional con filtro por área (RF-07, RF-15)."""
    solicitudes = SolicitudAcceso.objects.select_related(
        "id_expediente", "id_usuario", "id_usuario_direccion"
    ).all()[:100]
    return render(
        request,
        "accesos_excepcionales/lista.html",
        {
            "solicitudes": solicitudes,
            "area": getattr(request.user, "tipo_area", None),
        },
    )
