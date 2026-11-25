"""Vistas del dominio seguimiento (backend base)."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import SeguimientoAtencion


@login_required
def lista_atenciones(request):
    """Listado de atenciones con filtro de visibilidad por área (RF-04, RF-07)."""
    atenciones = SeguimientoAtencion.objects.select_related("id_expediente", "id_usuario").all()[:50]
    return render(
        request,
        "seguimiento/lista.html",
        {
            "atenciones": atenciones,
            "area": getattr(request.user, "tipo_area", None),
        },
    )
