"""Vistas del dominio alertas (backend base)."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Alerta


@login_required
def lista_alertas(request):
    """Listado de alertas activas priorizado por riesgo (RF-10, RF-07, RN-45)."""
    alertas = Alerta.objects.select_related("id_expediente", "id_expediente__id_mujer", "id_usuario_resuelve").filter(
        estado="Activa"
    ).order_by("-fecha_generacion")[:100]
    return render(
        request,
        "alertas/lista.html",
        {
            "alertas": alertas,
            "area": getattr(request.user, "tipo_area", None),
        },
    )
