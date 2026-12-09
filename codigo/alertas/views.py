"""Vistas del dominio alertas (backend base)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from seguimiento.models import SeguimientoAtencion
from .models import Alerta


AREAS_QUE_PUEDEN_REVALORAR = (
    "Trabajo Social",
    "Psicología",
    "Asesoría Jurídica",
    "Dirección",
)
NIVELES_RIESGO = ("Bajo", "Medio", "Alto", "No valorado / Por determinar")


@login_required
def lista_alertas(request):
    """Listado de alertas activas priorizado por riesgo (RF-10, RF-07, RN-45)."""
    alertas = Alerta.objects.select_related("id_expediente", "id_expediente__id_mujer", "id_usuario_resuelve").filter(
        estado="Activa"
    ).order_by("-fecha_generacion", "-id_expediente", "-no_alerta")[:100]
    return render(
        request,
        "alertas/lista.html",
        {
            "alertas": alertas,
            "area": getattr(request.user, "tipo_area", None),
        },
    )


@login_required
def revalorar_alerta(request, no_alerta, id_expediente):
    """Registra una revaloración de riesgo y, si baja a Bajo, resuelve la alerta."""
    area = getattr(request.user, "tipo_area", None)
    if area not in AREAS_QUE_PUEDEN_REVALORAR:
        messages.error(request, "Su área no tiene permiso para revalorar alertas de riesgo.")
        return redirect("usuarios:dashboard")

    alerta = get_object_or_404(
        Alerta.objects.select_related("id_expediente", "id_expediente__id_mujer"),
        no_alerta=no_alerta,
        id_expediente=id_expediente,
        tipo_alerta="Riesgo elevado",
        estado="Activa",
    )
    expediente = alerta.id_expediente
    ultima_atencion = (
        SeguimientoAtencion.objects.filter(id_expediente=expediente)
        .order_by("-fecha_atencion", "-no_atencion")
        .first()
    )
    nivel_actual = (
        ultima_atencion.nivel_riesgo
        if ultima_atencion and ultima_atencion.nivel_riesgo
        else expediente.riesgo_inicial
    )

    nivel_seleccionado = ""
    justificacion = ""
    errores = []
    if request.method == "POST":
        nivel_seleccionado = request.POST.get("nivel_riesgo", "").strip()
        justificacion = request.POST.get("justificacion", "").strip()
        if nivel_seleccionado not in NIVELES_RIESGO:
            errores.append("Seleccione un nivel de riesgo válido.")
        if not justificacion:
            errores.append("La justificación de la revaloración es obligatoria.")

        if errores:
            for error in errores:
                messages.error(request, error)
        else:
            ahora = timezone.now()
            try:
                with transaction.atomic():
                    ultimo_no_atencion = SeguimientoAtencion.objects.filter(
                        id_expediente=expediente
                    ).aggregate(Max("no_atencion"))["no_atencion__max"] or 0
                    SeguimientoAtencion.objects.create(
                        no_atencion=ultimo_no_atencion + 1,
                        id_expediente=expediente,
                        id_usuario=request.user,
                        fecha_atencion=ahora.date(),
                        motivo_atencion="Revaloración de riesgo",
                        nivel_riesgo=nivel_seleccionado,
                        notas_detalladas=None,
                        resumen_atencion=justificacion,
                        resultado=f"Nivel de riesgo revalorado a {nivel_seleccionado}.",
                    )

                    auditoria = (
                        f"Revaloración ({ahora:%d/%m/%Y %H:%M}) por "
                        f"{request.user.nombre_empleado} ({area}): "
                        f"riesgo {nivel_actual} → {nivel_seleccionado}. "
                        f"Justificación: {justificacion}"
                    )
                    alerta.motivo = f"{alerta.motivo}\n{auditoria}" if alerta.motivo else auditoria

                    if nivel_seleccionado == "Bajo":
                        alerta.estado = "Atendida/Resuelta"
                        alerta.id_usuario_resuelve = request.user
                        alerta.fecha_hora_resolucion = ahora
                        alerta.accion_resolucion = (
                            f"Riesgo revalorado de {nivel_actual} a Bajo. "
                            f"Justificación: {justificacion}"
                        )
                    alerta.save()

                if nivel_seleccionado == "Bajo":
                    messages.success(request, "Revaloración registrada y alerta resuelta.")
                else:
                    messages.success(request, "Revaloración registrada. La alerta permanece activa.")
                return redirect("usuarios:dashboard")
            except Exception:
                messages.error(request, "No se pudo guardar la revaloración. La alerta sigue activa.")

    return render(
        request,
        "alertas/revalorar.html",
        {
            "alerta": alerta,
            "expediente": expediente,
            "nivel_actual": nivel_actual,
            "nivel_seleccionado": nivel_seleccionado,
            "justificacion": justificacion,
            "niveles_riesgo": NIVELES_RIESGO,
            "area": area,
        },
    )
