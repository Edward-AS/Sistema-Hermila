"""Vistas del dominio expedientes (backend base)."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.utils import timezone

from .models import (
    Expediente, Mujer, Contacto, EstudioSocioeconomico,
    ViolenciaExpediente, Agresor, CierreExpediente,
)
from seguimiento.models import SeguimientoAtencion
from canalizaciones.models import CanalizacionExterna
from alertas.models import Alerta


@login_required
def lista_expedientes(request):
    """Listado de expedientes con búsqueda simple (RF-06). Filtro de visibilidad por área en backend (RF-07)."""
    expedientes = Expediente.objects.select_related("id_mujer", "id_usuario_recepcion").all()

    # Búsqueda simple por parámetros GET
    q_nombre = request.GET.get("q_nombre")
    q_expediente = request.GET.get("q_expediente")
    q_contacto = request.GET.get("q_contacto")

    if q_nombre:
        expedientes = expedientes.filter(id_mujer__nombre_completo__icontains=q_nombre)
    if q_expediente:
        expedientes = expedientes.filter(id_expediente=q_expediente)
    if q_contacto:
        expedientes = expedientes.filter(
            id_mujer__telefono__icontains=q_contacto
        ) | expedientes.filter(id_mujer__curp__icontains=q_contacto)

    expedientes = expedientes.order_by("-id_expediente")[:100]
    return render(
        request,
        "expedientes/lista.html",
        {"expedientes": expedientes, "area": getattr(request.user, "tipo_area", None)},
    )


@login_required
def nuevo_expediente(request):
    """Vista de formulario para registro de nuevo caso (RF-01, P-04).

    En Fase 2 se conectará al servicio de creación que valida los 6 campos
    obligatorios, detecta duplicados (RF-03) y asigna folio único (RF-08).
    """
    fecha_hoy = timezone.now().date()
    return render(
        request,
        "expedientes/nuevo.html",
        {"fecha_hoy": fecha_hoy, "area": getattr(request.user, "tipo_area", None)},
    )


@login_required
def detalle_expediente(request, pk):
    """Detalle del expediente con pestañas (P-09). Visibilidad filtrada por área (RF-07)."""
    expediente = get_object_or_404(Expediente, id_expediente=pk)
    mujer = expediente.id_mujer

    # Datos relacionados
    estudio = EstudioSocioeconomico.objects.filter(id_mujer=mujer).first()
    contactos = Contacto.objects.filter(id_mujer=mujer)
    agresores = Agresor.objects.filter(id_expediente=expediente)
    violencias = ViolenciaExpediente.objects.filter(id_expediente=expediente)
    atenciones = SeguimientoAtencion.objects.filter(id_expediente=expediente).select_related("id_usuario").order_by("fecha_atencion", "no_atencion")
    canalizaciones = CanalizacionExterna.objects.filter(id_expediente=expediente).select_related("id_usuario_solicita", "id_usuario_seguimiento")
    cierre = CierreExpediente.objects.filter(id_expediente=expediente).first()
    alertas_caso = Alerta.objects.filter(id_expediente=expediente, estado="Activa")

    area = getattr(request.user, "tipo_area", None)
    es_direccion = area == "Dirección"

    # Determinar si se pueden ver notas detalladas según visibilidad (RF-07)
    puede_ver_notas = es_direccion or area == "Psicología"

    return render(
        request,
        "expedientes/detalle.html",
        {
            "expediente": expediente,
            "estudio": estudio,
            "contactos": contactos,
            "agresores": agresores,
            "violencias": violencias,
            "atenciones": atenciones,
            "canalizaciones": canalizaciones,
            "cierre": cierre,
            "alertas_caso": alertas_caso,
            "area": area,
            "es_direccion": es_direccion,
            "puede_ver_notas": puede_ver_notas,
        },
    )
