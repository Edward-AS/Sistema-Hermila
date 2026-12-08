"""Vistas del dominio accesos excepcionales (RF-15)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Max
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from expedientes.models import Expediente
from .models import SolicitudAcceso


def _es_direccion(usuario):
    return getattr(usuario, "tipo_area", None) == "Dirección"


@login_required
def lista_solicitudes(request):
    """Listado de solicitudes de acceso excepcional con filtro por área (RF-07, RF-15).

    Personal operativo ve solo sus solicitudes (sin botones de resolución).
    Dirección ve todas con botones Autorizar/Rechazar.
    """
    area = getattr(request.user, "tipo_area", None)
    es_direccion = _es_direccion(request.user)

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


@login_required
def crear_solicitud(request):
    """Crear una solicitud de acceso excepcional (solo personal operativo)."""
    if _es_direccion(request.user):
        messages.error(request, "El personal de Dirección no puede crear solicitudes de acceso excepcional.")
        return redirect("accesos_excepcionales:lista")

    if request.method == "POST":
        id_expediente = request.POST.get("id_expediente")
        info_solicitada = request.POST.get("info_solicitada", "").strip()
        motivo_solicitud = request.POST.get("motivo_solicitud", "").strip()
        observacion_adicional = request.POST.get("observacion_adicional", "").strip() or None

        if not id_expediente or not info_solicitada or not motivo_solicitud:
            messages.error(request, "Debe completar expediente, información solicitada y motivo.")
            return redirect("accesos_excepcionales:crear")

        expediente = get_object_or_404(Expediente, id_expediente=id_expediente)

        # Calcular consecutivo no_solicitud por expediente
        ultimo = SolicitudAcceso.objects.filter(id_expediente=id_expediente).aggregate(
            Max("no_solicitud")
        )["no_solicitud__max"] or 0
        nuevo_no = ultimo + 1

        solicitud = SolicitudAcceso(
            no_solicitud=nuevo_no,
            id_expediente=expediente,
            id_usuario=request.user,
            motivo_solicitud=motivo_solicitud,
            info_solicitada=info_solicitada,
            observacion_adicional=observacion_adicional,
            fecha_hora_solicitud=timezone.now(),
            estado="Pendiente",
        )
        solicitud.save()

        messages.success(request, "Solicitud de acceso excepcional creada correctamente. Queda pendiente de evaluación por Dirección.")
        return redirect("accesos_excepcionales:lista")

    # GET: mostrar expedientes activos para seleccionar
    expedientes = Expediente.objects.select_related("id_mujer").all().order_by("-id_expediente")[:100]
    expediente_preseleccionado = request.GET.get("expediente")
    return render(
        request,
        "accesos_excepcionales/crear.html",
        {
            "expedientes": expedientes,
            "area": getattr(request.user, "tipo_area", None),
            "expediente_preseleccionado": expediente_preseleccionado,
        },
    )


@login_required
def resolver_solicitud(request, no_solicitud, id_expediente):
    """Aprobar o rechazar una solicitud (solo Dirección / Coordinación).

    Filtra explícitamente por ambos campos de la CompositePrimaryKey
    (no_solicitud, id_expediente) para garantizar que el UPDATE afecte
    la fila correcta en MySQL.
    """
    if not _es_direccion(request.user):
        messages.error(request, "Solo el personal de Dirección puede evaluar solicitudes de acceso excepcional.")
        return redirect("accesos_excepcionales:lista")

    # Buscar usando ambos campos de la CompositePrimaryKey
    solicitud = get_object_or_404(
        SolicitudAcceso,
        no_solicitud=no_solicitud,
        id_expediente=id_expediente,
        estado="Pendiente",
    )

    if request.method == "POST":
        decision = request.POST.get("decision")
        motivo_decision = request.POST.get("motivo_decision", "").strip()
        periodo_autorizado = request.POST.get("periodo_autorizado", "").strip() or None
        fecha_hora_fin = request.POST.get("fecha_hora_fin_acceso") or None

        if not decision or not motivo_decision:
            messages.error(request, "Debe seleccionar una decisión y escribir el motivo.")
            return redirect("accesos_excepcionales:resolver", no_solicitud=no_solicitud, id_expediente=id_expediente)

        solicitud.estado = "Aprobada" if decision == "aprobar" else "Rechazada"
        solicitud.id_usuario_direccion = request.user
        solicitud.fecha_hora_decision = timezone.now()
        solicitud.motivo_decision = motivo_decision

        if decision == "aprobar":
            if not periodo_autorizado or not fecha_hora_fin:
                messages.error(request, "Para aprobar debe indicar el periodo autorizado y la fecha/hora límite de acceso.")
                return redirect("accesos_excepcionales:resolver", no_solicitud=no_solicitud, id_expediente=id_expediente)
            solicitud.periodo_autorizado = periodo_autorizado
            solicitud.fecha_hora_fin_acceso = fecha_hora_fin
            messages.success(request, "Solicitud aprobada. El acceso temporal queda vigente hasta la fecha límite indicada.")
        else:
            messages.success(request, "Solicitud rechazada. La información restringida permanece bloqueada.")

        solicitud.save()
        return redirect("accesos_excepcionales:lista")

    return render(
        request,
        "accesos_excepcionales/resolver.html",
        {
            "solicitud": solicitud,
            "area": getattr(request.user, "tipo_area", None),
        },
    )
