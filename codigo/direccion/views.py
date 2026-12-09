"""Vistas del dominio Dirección (RF-11, RF-12) — solo Dirección / Coordinación."""

from calendar import monthrange
from datetime import timedelta

from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Max
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone

from expedientes.models import Expediente, CierreExpediente, ViolenciaExpediente
from seguimiento.models import SeguimientoAtencion, TipoAtencion
from canalizaciones.models import CanalizacionExterna, TipoCanalizacion
from alertas.models import Alerta
from direccion.models import AccionEspecial
from usuarios.models import Usuario

AREAS_DESTINATARIAS = (
    "Recepción",
    "Trabajo Social",
    "Psicología",
    "Asesoría Jurídica",
    "Personal de canalizaciones",
)
TIPOS_RECURSO = (
    "Coordinar la intervención de recursos del Instituto",
    "Autorizar una acción excepcional",
)
TIPOS_ACCIONES_PANEL = (
    "Dar instrucciones para la atención de una situación de riesgo",
    *TIPOS_RECURSO,
)


def direccion_requerida(view_func):
    """Decorador que restringe acceso a usuarios con rol Dirección."""
    from functools import wraps

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.shortcuts import redirect
            return redirect("usuarios:login")
        if getattr(request.user, "tipo_area", None) != "Dirección":
            raise PermissionDenied("Solo el personal de Dirección puede acceder a este módulo.")
        return view_func(request, *args, **kwargs)

    return _wrapped


@login_required
@direccion_requerida
def panel_direccion(request):
    """Panel de Dirección: instrucciones, acciones especiales y casos prioritarios."""
    usuario = request.user

    expedientes_activos = (
        Expediente.objects.filter(estado_caso__in=["Activo", "En seguimiento", "Canalizado"])
        .select_related("id_mujer")
        .order_by("-id_expediente")
    )

    # Casos prioritarios: expedientes activos con alerta de riesgo elevada
    expedientes_prioritarios = (
        Expediente.objects.filter(estado_caso__in=["Activo", "En seguimiento", "Canalizado"])
        .filter(riesgo_inicial__in=["Alto", "Medio"])
        .select_related("id_mujer")
        .order_by("-id_expediente")[:10]
    )

    casos_prioritarios = []
    for e in expedientes_prioritarios:
        casos_prioritarios.append({
            "id_expediente": e.id_expediente,
            "nombre_mujer": e.id_mujer.nombre_completo if e.id_mujer else "—",
            "nivel_riesgo": e.riesgo_inicial,
        })

    # Instrucciones y recursos emitidos (últimas 10 acciones del panel)
    instrucciones_qs = AccionEspecial.objects.filter(
        tipo_accion__in=TIPOS_ACCIONES_PANEL
    ).select_related("id_expediente__id_mujer", "id_usuario_direccion").order_by(
        "-fecha_hora_accion", "-id_expediente", "-no_accion"
    )[:10]

    instrucciones_emitidas = []
    for inst in instrucciones_qs:
        instrucciones_emitidas.append({
            "id_expediente": inst.id_expediente.id_expediente if inst.id_expediente else "—",
            "fecha_hora_accion": inst.fecha_hora_accion,
            "tipo_accion": inst.tipo_accion,
            "descripcion_instruccion": inst.descripcion_instruccion,
        })

    return render(
        request,
        "direccion/panel.html",
        {
            "usuario": usuario,
            "expedientes_activos": expedientes_activos,
            "areas_destinatarias": AREAS_DESTINATARIAS,
            "casos_prioritarios": casos_prioritarios,
            "instrucciones_emitidas": instrucciones_emitidas,
        },
    )


@login_required
@direccion_requerida
def emitir_instruccion(request):
    """Guarda una instrucción de Dirección vinculada a un expediente activo."""
    if request.method != "POST":
        return redirect("direccion:panel")

    area_destinataria = request.POST.get("area_destinataria", "").strip()
    folio = request.POST.get("folio_expediente", "").strip()
    descripcion = request.POST.get("instruccion", "").strip()

    if area_destinataria not in AREAS_DESTINATARIAS:
        messages.error(request, "Seleccione un área destinataria válida.")
        return redirect("direccion:panel")
    if not descripcion:
        messages.error(request, "Escriba el contenido de la instrucción.")
        return redirect("direccion:panel")
    try:
        folio = int(folio)
    except (TypeError, ValueError):
        messages.error(request, "Seleccione un expediente activo válido.")
        return redirect("direccion:panel")

    estados_activos = ["Activo", "En seguimiento", "Canalizado"]
    expediente = Expediente.objects.filter(
        id_expediente=folio,
        estado_caso__in=estados_activos,
    ).first()
    if not expediente:
        messages.error(request, "El expediente seleccionado no existe o ya no está activo.")
        return redirect("direccion:panel")

    try:
        with transaction.atomic():
            expediente = Expediente.objects.select_for_update().get(
                id_expediente=folio,
                estado_caso__in=estados_activos,
            )
            ultimo = AccionEspecial.objects.filter(id_expediente=expediente).aggregate(
                Max("no_accion")
            )["no_accion__max"] or 0
            AccionEspecial.objects.create(
                no_accion=ultimo + 1,
                id_expediente=expediente,
                id_usuario_direccion=request.user,
                fecha_hora_accion=timezone.now(),
                tipo_accion="Dar instrucciones para la atención de una situación de riesgo",
                descripcion_instruccion=f"Área destinataria: {area_destinataria}\n\n{descripcion}",
            )
    except Exception:
        messages.error(request, "No se pudo guardar la instrucción. Revise el expediente e intente nuevamente.")
        return redirect("direccion:panel")

    messages.success(request, f"Instrucción enviada a {area_destinataria} para el expediente #{folio}.")
    return redirect("direccion:panel")


@login_required
@direccion_requerida
def asignar_recurso(request):
    """Asignar recurso a un expediente activo (RF-11)."""
    if request.method != "POST":
        return redirect("direccion:panel")

    folio = request.POST.get("folio_expediente", "").strip()
    tipo_recurso = request.POST.get("tipo_recurso", "").strip()
    descripcion = request.POST.get("descripcion", "").strip()

    if tipo_recurso not in TIPOS_RECURSO:
        messages.error(request, "Seleccione un tipo de recurso válido.")
        return redirect("direccion:panel")
    if not descripcion:
        messages.error(request, "Escriba la descripción del recurso.")
        return redirect("direccion:panel")
    try:
        folio = int(folio)
    except (TypeError, ValueError):
        messages.error(request, "Seleccione un expediente activo válido.")
        return redirect("direccion:panel")

    estados_activos = ["Activo", "En seguimiento", "Canalizado"]
    try:
        with transaction.atomic():
            expediente = Expediente.objects.select_for_update().filter(
                id_expediente=folio,
                estado_caso__in=estados_activos,
            ).first()
            if not expediente:
                messages.error(request, "El expediente seleccionado no existe o ya no está activo.")
                return redirect("direccion:panel")

            ultimo = AccionEspecial.objects.filter(id_expediente=expediente).aggregate(
                Max("no_accion")
            )["no_accion__max"] or 0
            AccionEspecial.objects.create(
                no_accion=ultimo + 1,
                id_expediente=expediente,
                id_usuario_direccion=request.user,
                fecha_hora_accion=timezone.now(),
                tipo_accion=tipo_recurso,
                descripcion_instruccion=descripcion,
            )
    except Exception:
        messages.error(request, "No se pudo guardar la asignación del recurso. Intente nuevamente.")
        return redirect("direccion:panel")

    messages.success(request, f"Recurso asignado correctamente al expediente #{folio}.")
    return redirect("direccion:panel")


def _panel_con_error(request, mensaje_error):
    """Renderiza panel con mensaje de error."""
    expedientes_activos = (
        Expediente.objects.filter(estado_caso__in=["Activo", "En seguimiento", "Canalizado"])
        .select_related("id_mujer")
        .order_by("-id_expediente")[:10]
    )
    casos_prioritarios = [
        {
            "id_expediente": e.id_expediente,
            "nombre_mujer": e.id_mujer.nombre_completo if e.id_mujer else "—",
            "nivel_riesgo": e.riesgo_inicial,
        }
        for e in expedientes_activos
    ]
    instrucciones_qs = AccionEspecial.objects.filter(
        tipo_accion__in=TIPOS_ACCIONES_PANEL
    ).select_related("id_expediente__id_mujer", "id_usuario_direccion").order_by(
        "-fecha_hora_accion", "-id_expediente", "-no_accion"
    )[:10]
    instrucciones_emitidas = [
        {
            "id_expediente": inst.id_expediente.id_expediente if inst.id_expediente else "—",
            "fecha_hora_accion": inst.fecha_hora_accion,
            "tipo_accion": inst.tipo_accion,
            "descripcion_instruccion": inst.descripcion_instruccion,
        }
        for inst in instrucciones_qs
    ]
    return render(
        request,
        "direccion/panel.html",
        {
            "usuario": request.user,
            "casos_prioritarios": casos_prioritarios,
            "instrucciones_emitidas": instrucciones_emitidas,
            "mensaje_error": mensaje_error,
            "expedientes_activos": expedientes_activos,
            "areas_destinatarias": AREAS_DESTINATARIAS,
        },
    )


@login_required
@direccion_requerida
def reportes_estadisticos(request):
    """Módulo de reportes y estadísticas generales.

    Exclusivo para Dirección / Coordinación.
    Calcula métricas agregadas y anónimas (sin datos personales) considerando
    expedientes activos y cerrados, con filtro opcional por periodo.
    """
    periodo = request.GET.get("periodo") or "mensual"
    if periodo not in ("mensual", "trimestral", "anual", "personalizado"):
        periodo = "mensual"
    fecha_desde = request.GET.get("fecha_desde") or ""
    fecha_hasta = request.GET.get("fecha_hasta") or ""
    error_fecha = None

    # Validar rango de fechas antes de cualquier consulta
    if periodo == "personalizado":
        if fecha_desde and fecha_hasta:
            if fecha_desde > fecha_hasta:
                error_fecha = "El rango de fechas no es válido: la fecha de inicio debe ser anterior o igual a la fecha final."
        elif fecha_desde or fecha_hasta:
            error_fecha = "Para el periodo personalizado debe especificar ambas fechas."

    # Construir queryset base de expedientes (todos, activos y cerrados)
    expedientes = Expediente.objects.all()

    # Aplicar filtro de fecha solo cuando se especifica un periodo concreto
    if periodo == "mensual":
        hoy = timezone.now().date()
        inicio = hoy.replace(day=1)
        fin = hoy.replace(day=monthrange(hoy.year, hoy.month)[1])
        expedientes = expedientes.filter(fecha_primera_atencion__range=[inicio, fin])
    elif periodo == "trimestral":
        hoy = timezone.now().date()
        trimestre = (hoy.month - 1) // 3
        mes_inicio = trimestre * 3 + 1
        mes_fin = mes_inicio + 2
        inicio = hoy.replace(month=mes_inicio, day=1)
        fin = hoy.replace(month=mes_fin, day=monthrange(hoy.year, mes_fin)[1])
        expedientes = expedientes.filter(fecha_primera_atencion__range=[inicio, fin])
    elif periodo == "anual":
        hoy = timezone.now().date()
        inicio = hoy.replace(month=1, day=1)
        fin = hoy.replace(month=12, day=31)
        expedientes = expedientes.filter(fecha_primera_atencion__range=[inicio, fin])
    elif periodo == "personalizado" and fecha_desde and fecha_hasta:
        expedientes = expedientes.filter(fecha_primera_atencion__range=[fecha_desde, fecha_hasta])

    expediente_ids = expedientes.values_list("id_expediente", flat=True)

    # --- Métricas agregadas (anonimizadas, sin datos personales) ---
    total_casos = expedientes.count()

    # Por estado
    estados_qs = expedientes.values("estado_caso").annotate(cantidad=Count("id_expediente"))
    estados_map = {e["estado_caso"]: e["cantidad"] for e in estados_qs}

    # Tipos de violencia (llave compuesta: clave_violencia + id_expediente)
    tipos_violencia_qs = (
        ViolenciaExpediente.objects.filter(id_expediente__in=expediente_ids)
        .values("tipo_violencia")
        .annotate(cantidad=Count("id_expediente"))
        .order_by("-cantidad")
    )

    # Niveles de riesgo (riesgo_inicial del expediente)
    niveles_riesgo_qs = (
        expedientes.values("riesgo_inicial")
        .annotate(cantidad=Count("id_expediente"))
        .order_by("riesgo_inicial")
    )

    # Casos pendientes (alertas activas de tipo "Caso pendiente de atención")
    casos_pendientes = Alerta.objects.filter(
        id_expediente__in=expediente_ids,
        tipo_alerta="Caso pendiente de atención",
        estado="Activa",
    ).count()

    # Tipos de atención (llave compuesta: clave_tipo_atencion + no_atencion + id_expediente)
    tipos_atencion_qs = (
        TipoAtencion.objects.filter(id_expediente__in=expediente_ids)
        .values("tipo_atencion")
        .annotate(cantidad=Count("id_expediente"))
        .order_by("-cantidad")
    )

    # Canalizaciones y resultados
    canalizaciones_qs = CanalizacionExterna.objects.filter(id_expediente__in=expediente_ids)
    total_canalizaciones = canalizaciones_qs.count()
    resultados_canalizacion_qs = (
        canalizaciones_qs.exclude(resultado_canalizacion__isnull=True)
        .exclude(resultado_canalizacion="")
        .values("resultado_canalizacion")
        .annotate(cantidad=Count("id_expediente"))
        .order_by("-cantidad")
    )

    # Tiempo promedio en seguimiento (días) para expedientes cerrados
    tiempo_promedio_seguimiento = None
    expedientes_cerrados = expedientes.filter(estado_caso="Cerrado")
    if expedientes_cerrados.exists():
        cerrados_ids = expedientes_cerrados.values_list("id_expediente", flat=True)
        cierres = CierreExpediente.objects.filter(id_expediente__in=cerrados_ids).select_related("id_expediente")
        dias = []
        for cierre in cierres:
            exp = cierre.id_expediente
            delta = (cierre.fecha_cierre - exp.fecha_primera_atencion).days
            dias.append(delta)
        if dias:
            tiempo_promedio_seguimiento = round(sum(dias) / len(dias), 1)
    
    estado_predominante = (
        max(estados_map, key=estados_map.get)
        if estados_map and any(estados_map.values())
        else "—"
    )

    pct = lambda n: round((n / total_casos) * 100, 1) if total_casos > 0 else 0
    activos_y_seg = estados_map.get("Activo", 0) + estados_map.get("En seguimiento", 0)

    contexto = {
        "usuario": request.user,
        "periodo": periodo,
        "fecha_desde": fecha_desde,
        "fecha_hasta": fecha_hasta,
        "error_fecha": error_fecha,
        "estado_predominante": estado_predominante,
        # Tarjetas
        "total_casos": total_casos,
        "casos_activos": estados_map.get("Activo", 0),
        "casos_en_seguimiento": estados_map.get("En seguimiento", 0),
        "casos_canalizado": estados_map.get("Canalizado", 0),
        "casos_inactivo": estados_map.get("Inactivo", 0),
        "casos_cerrados": estados_map.get("Cerrado", 0),
        "casos_pendientes": casos_pendientes,
        "total_canalizaciones": total_canalizaciones,
        "tiempo_promedio_seguimiento": tiempo_promedio_seguimiento,
        # Porcentajes para la tabla resumen
        "pct_activos_seg": pct(activos_y_seg),
        "pct_cerrados": pct(estados_map.get("Cerrado", 0)),
        "pct_canalizado": pct(estados_map.get("Canalizado", 0)),
        "pct_inactivo": pct(estados_map.get("Inactivo", 0)),
        # Datos para gráficas (JSON)
        "estados_labels": [e["estado_caso"] for e in estados_qs],
        "estados_data": [e["cantidad"] for e in estados_qs],
        "violencia_labels": [v["tipo_violencia"] for v in tipos_violencia_qs],
        "violencia_data": [v["cantidad"] for v in tipos_violencia_qs],
        "riesgo_labels": [r["riesgo_inicial"] for r in niveles_riesgo_qs],
        "riesgo_data": [r["cantidad"] for r in niveles_riesgo_qs],
        "atencion_labels": [a["tipo_atencion"] for a in tipos_atencion_qs],
        "atencion_data": [a["cantidad"] for a in tipos_atencion_qs],
        "canalizacion_labels": [c["resultado_canalizacion"] for c in resultados_canalizacion_qs],
        "canalizacion_data": [c["cantidad"] for c in resultados_canalizacion_qs],
    }

    return render(request, "direccion/reportes.html", contexto)
