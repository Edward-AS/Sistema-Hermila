"""Vistas del dominio canalizaciones (backend base)."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import CanalizacionExterna


@login_required
def lista_canalizaciones(request):
    """Listado de canalizaciones con filtro por área (RF-09, RF-07)."""
    canalizaciones = CanalizacionExterna.objects.select_related(
        "id_expediente", "id_usuario_solicita", "id_usuario_seguimiento"
    ).all()[:50]
    return render(
        request,
        "canalizaciones/lista.html",
        {
            "canalizaciones": canalizaciones,
            "area": getattr(request.user, "tipo_area", None),
        },
    )
