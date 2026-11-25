"""Vistas del dominio expedientes (backend base - interfaces HTML pendientes)."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Expediente


@login_required
def lista_expedientes(request):
    """Listado base de expedientes (RF-06). Filtro por visibilidad en backend."""
    expedientes = Expediente.objects.select_related("id_mujer").all()[:50]
    return render(
        request,
        "expedientes/lista.html",
        {"expedientes": expedientes, "area": getattr(request.user, "tipo_area", None)},
    )
