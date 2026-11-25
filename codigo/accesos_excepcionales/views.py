"""Vistas del dominio accesos excepcionales (RF-15)."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import SolicitudAcceso


@login_required
def lista_solicitudes(request):
    """Listado de solicitudes de acceso excepcional con filtro por área (RF-07, RF-15).

    Personal operativo ve solo sus solicitudes (sin botones de resolución).
    Dirección ve todas con botones Autorizar/Rechazar.
    """
    area = getattr(request.user, "tipo_area", None)
    es_direccion = area == "Dirección"

    if es_direccion:
        solicitudes = SolicitudAcceso.objects.select_related(
            "id_expediente", "id_usuario", "id_usuario_direccion"
        ).all().order_by("-fecha_hora_solicitud")
    else:
        solicitudes = SolicitudAcceso.objects.select_related(
            "id_expediente", "id_usuario", "id_usuario_direccion"
        ).filter(id_usuario=request.user).order_by("-fecha_hora_solicitud")

    solicitudes_pendientes = solicitudes.filter(estado="Pendiente")
    solicitudes_resueltas = solicitudes.exclude(estado="Pendiente")

    return render(
        request,
        "accesos_excepcionales/lista.html",
        {
            "solicitudes_pendientes": solicitudes_pendientes,
            "solicitudes_resueltas": solicitudes_resueltas,
            "area": area,
            "es_direccion": es_direccion,
        },
    )
