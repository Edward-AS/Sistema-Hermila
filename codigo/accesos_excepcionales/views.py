"""Vistas del dominio accesos excepcionales (RF-15)."""

from datetime import timedelta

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

    # Detectar decisión desde la URL para enfocar la vista
    decision_url = request.GET.get("decision", "aprobar")
    if decision_url not in ("aprobar", "rechazar"):
        decision_url = "aprobar"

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
            if not fecha_hora_fin:
                messages.error(request, "Para aprobar debe indicar la fecha y hora límite de acceso.")
                return redirect("accesos_excepcionales:resolver", no_solicitud=no_solicitud, id_expediente=id_expediente)

            # Validar que la fecha límite sea futura (compatible con USE_TZ True o False)
            ahora = timezone.now()
            fecha_fin_dt = timezone.datetime.fromisoformat(fecha_hora_fin)
            if timezone.is_aware(ahora) and timezone.is_naive(fecha_fin_dt):
                fecha_fin_dt = timezone.make_aware(fecha_fin_dt)
            elif timezone.is_naive(ahora) and timezone.is_aware(fecha_fin_dt):
                fecha_fin_dt = timezone.make_naive(fecha_fin_dt)

            if fecha_fin_dt <= ahora:
                messages.error(request, "La fecha y hora límite debe ser posterior a la fecha actual.")
                return redirect("accesos_excepcionales:resolver", no_solicitud=no_solicitud, id_expediente=id_expediente)

            # Calcular periodo_autorizado automáticamente desde ahora hasta fecha_limite
            delta = fecha_fin_dt - ahora
            total_segundos = int(delta.total_seconds())
            dias = total_segundos // 86400
            horas = (total_segundos % 86400) // 3600
            minutos = (total_segundos % 3600) // 60
            partes = []
            if dias > 0:
                partes.append(f"{dias} días" if dias > 1 else f"{dias} día")
            if horas > 0:
                partes.append(f"{horas} horas" if horas > 1 else f"{horas} hora")
            if minutos > 0 or not partes:
                partes.append(f"{minutos} minutos" if minutos > 1 else f"{minutos} minuto")
            periodo_calculado = ", ".join(partes) if partes else "menos de un minuto"

            solicitud.periodo_autorizado = periodo_calculado
            solicitud.fecha_hora_fin_acceso = fecha_fin_dt
            messages.success(request, "Solicitud aprobada. El acceso temporal queda vigente hasta la fecha límite indicada.")
        else:
            solicitud.periodo_autorizado = None
            solicitud.fecha_hora_fin_acceso = None
            messages.success(request, "Solicitud rechazada. La información restringida permanece bloqueada.")

        solicitud.save()
        return redirect("accesos_excepcionales:lista")

    return render(
        request,
        "accesos_excepcionales/resolver.html",
        {
            "solicitud": solicitud,
            "area": getattr(request.user, "tipo_area", None),
            "decision_actual": decision_url,
            "motivo_decision_prellenado": solicitud.motivo_decision or "",
            "fecha_limite_prellenada": solicitud.fecha_hora_fin_acceso.strftime("%Y-%m-%dT%H:%M") if solicitud.fecha_hora_fin_acceso else "",
        },
    )