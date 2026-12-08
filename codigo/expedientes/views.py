"""Vistas del dominio expedientes (backend base)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, get_object_or_404, redirect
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


TIPOS_VIOLENCIA = [
    "Psicológica", "Física", "Sexual", "Económica",
    "Patrimonial", "Otro", "No especificado / Por determinar",
]

@login_required
def nuevo_expediente(request):
    """Vista para registro de nuevo caso (RF-01, P-04).

    Maneja GET (mostrar formulario) y POST (guardar expediente con validación y transacción).
    """
    
    if request.method == "POST":
        return _procesar_nuevo_expediente(request)

    fecha_hoy = timezone.now().date()
    return render(
        request,
        "expedientes/nuevo.html",
        {
            "fecha_hoy": fecha_hoy, 
            "area": getattr(request.user, "tipo_area", None),
            "tipos_violencia": TIPOS_VIOLENCIA,
        },
    )


def _procesar_nuevo_expediente(request):
    """Procesa la creación de un nuevo expediente con validación y transacción atómica."""
    # Obtener datos del POST
    nombre_completo = request.POST.get("nombre_completo", "").strip()
    fecha_primera_atencion = request.POST.get("fecha_primera_atencion", "").strip()
    motivo_ayuda = request.POST.get("motivo_ayuda", "").strip()
    curp = request.POST.get("curp", "").strip() or None
    telefono = request.POST.get("telefono", "").strip() or None
    domicilio = request.POST.get("domicilio", "").strip() or None

    # Tipo de violencia (múltiple)
    tipos_violencia = request.POST.getlist("tipo_violencia")
    info_adicional_violencia = request.POST.get("info_adicional_violencia", "").strip() or None

    riesgo_inicial = request.POST.get("riesgo_inicial", "").strip()
    registrado_por = request.POST.get("registrado_por", "").strip()
    motivos_riesgo_inicial = request.POST.get("motivos_riesgo_inicial", "").strip() or None
    descripcion_sucesos = request.POST.get("descripcion_sucesos", "").strip() or None
    inicio_agresion = request.POST.get("inicio_agresion", "").strip() or None

    # Validaciones de negocio
    errores = []

    if not nombre_completo:
        errores.append("El nombre completo de la mujer es obligatorio.")
    if not fecha_primera_atencion:
        errores.append("La fecha de primera atención es obligatoria.")
    if not motivo_ayuda:
        errores.append("El motivo general de ayuda es obligatorio.")
    if not tipos_violencia:
        errores.append("Debe seleccionar al menos un tipo de violencia.")
    if "No especificado / Por determinar" in tipos_violencia and len(tipos_violencia) > 1:
        errores.append("La opción 'No especificado / Por determinar' es excluyente y no se puede combinar con otros tipos.")
    if "Otro" in tipos_violencia and not info_adicional_violencia:
        errores.append("Si selecciona 'Otro' en tipo de violencia, debe especificar información adicional.")
    if not riesgo_inicial:
        errores.append("La valoración inicial de riesgo es obligatoria.")
    if not registrado_por:
        errores.append("La persona que registra es obligatoria.")

    # Validar que el usuario sea de Recepción
    area_usuario = getattr(request.user, "tipo_area", None)
    if area_usuario != "Recepción":
        errores.append("Solo el personal de Recepción puede registrar la apertura de un expediente.")

    if errores:
        for error in errores:
            messages.error(request, error)
        fecha_hoy = timezone.now().date()
        return render(
            request,
            "expedientes/nuevo.html",
            {
                "fecha_hoy": fecha_hoy,
                "area": area_usuario,
                "datos_capturados": request.POST,
                "tipos_violencia": TIPOS_VIOLENCIA,
            },
        )

    try:
        with transaction.atomic():
            # 1. Crear o recuperar la Mujer (buscar por nombre completo exacto)
            mujer = Mujer.objects.filter(nombre_completo=nombre_completo).first()
            if not mujer:
                mujer = Mujer.objects.create(
                    nombre_completo=nombre_completo,
                    curp=curp,
                    telefono=telefono,
                    domicilio=domicilio,
                )
            else:
                # Actualizar campos opcionales si se proporcionaron y estaban vacíos
                cambios = False
                if curp and not mujer.curp:
                    mujer.curp = curp
                    cambios = True
                if telefono and not mujer.telefono:
                    mujer.telefono = telefono
                    cambios = True
                if domicilio and not mujer.domicilio:
                    mujer.domicilio = domicilio
                    cambios = True
                if cambios:
                    mujer.save()

            # 2. Obtener el usuario de Recepción autenticado
            usuario_recepcion = request.user

            # 3. Crear el Expediente (el folio id_expediente se asigna automático por AutoField)
            expediente = Expediente.objects.create(
                id_mujer=mujer,
                id_usuario_recepcion=usuario_recepcion,
                motivo_ayuda=motivo_ayuda,
                riesgo_inicial=riesgo_inicial,
                fecha_primera_atencion=fecha_primera_atencion,
                motivos_riesgo_inicial=motivos_riesgo_inicial,
                descripcion_sucesos=descripcion_sucesos,
                estado_caso="Activo",  # Según ENUM real de MySQL
                inicio_agresion=inicio_agresion,
            )

            # 4. Guardar Violencia_Expediente con CompositePrimaryKey(clave_violencia, id_expediente)
            for indice, tipo_violencia in enumerate(tipos_violencia, start=1):
                info_adicional = info_adicional_violencia if tipo_violencia == "Otro" else None
                ViolenciaExpediente.objects.create(
                    clave_violencia=indice,
                    id_expediente=expediente,
                    tipo_violencia=tipo_violencia,
                    info_adicional_violencia=info_adicional,
                )

            messages.success(
                request,
                f"Expediente registrado correctamente. Folio asignado: #{expediente.id_expediente}",
            )
            return redirect("expedientes:detalle", pk=expediente.id_expediente)

    except Exception as e:
        messages.error(request, f"Error al guardar el expediente: {str(e)}")
        fecha_hoy = timezone.now().date()
        return render(
            request,
            "expedientes/nuevo.html",
            {
                "fecha_hoy": fecha_hoy,
                "area": area_usuario,
                "datos_capturados": request.POST,
                "tipos_violencia": TIPOS_VIOLENCIA,
            },
        )


@login_required
def detalle_expediente(request, pk):
    """Detalle del expediente con pestañas (P-09).

    Visibilidad estricta por área y permisos excepcionales vigentes.
    No se muestran nomenclaturas técnicas internas en la interfaz.
    """
    expediente = get_object_or_404(Expediente, id_expediente=pk)
    mujer = expediente.id_mujer

    # Datos relacionados
    estudio = EstudioSocioeconomico.objects.filter(id_mujer=mujer).first()
    contactos = Contacto.objects.filter(id_mujer=mujer)
    agresores = Agresor.objects.filter(id_expediente=expediente)
    violencias = ViolenciaExpediente.objects.filter(id_expediente=expediente)
    atenciones_qs = SeguimientoAtencion.objects.filter(id_expediente=expediente).select_related("id_usuario").order_by("fecha_atencion", "no_atencion")
    canalizaciones = CanalizacionExterna.objects.filter(id_expediente=expediente).select_related("id_usuario_solicita", "id_usuario_seguimiento")
    cierre = CierreExpediente.objects.filter(id_expediente=expediente).first()
    alertas_caso = Alerta.objects.filter(id_expediente=expediente, estado="Activa")

    area = getattr(request.user, "tipo_area", None)
    es_direccion = area == "Dirección"

    # --- Verificar acceso excepcional vigente para este usuario y expediente ---
    # Import local para evitar dependencia cruzada de módulos
    from accesos_excepcionales.models import SolicitudAcceso

    acceso_excepcional_vigente = False
    fecha_limite_acceso = None
    solicitud_vigente = SolicitudAcceso.objects.filter(
        id_expediente=expediente,
        id_usuario=request.user,
        estado="Aprobada",
        fecha_hora_fin_acceso__gt=timezone.now(),
    ).first()

    if solicitud_vigente:
        acceso_excepcional_vigente = True
        fecha_limite_acceso = solicitud_vigente.fecha_hora_fin_acceso

    # Verificar si hay una solicitud aprobada ya vencida para este usuario y expediente
    solicitud_vencida = SolicitudAcceso.objects.filter(
        id_expediente=expediente,
        id_usuario=request.user,
        estado="Aprobada",
        fecha_hora_fin_acceso__lte=timezone.now(),
    ).first()

    # --- Procesar atenciones con visibilidad por registro ---
    # Cada registro de atención evalúa independientemente si el usuario puede ver
    # las notas clínicas/legales detalladas de ese registro.
    atenciones_con_visibilidad = []
    for at in atenciones_qs:
        area_atencion = getattr(at.id_usuario, "tipo_area", None)
        puede_ver_notas_detalladas = False

        if acceso_excepcional_vigente:
            # Con permiso excepcional vigente: modo solo lectura de todo
            puede_ver_notas_detalladas = True
        elif es_direccion:
            # Dirección NO ve notas detalladas sin permiso excepcional
            puede_ver_notas_detalladas = False
        elif area == area_atencion:
            # Cada área ve sus propias notas detalladas
            puede_ver_notas_detalladas = True
        # Recepción, Trabajo Social, Personal de canalizaciones:
        # nunca ven notas detalladas de otras áreas sin permiso excepcional
        # Psicología ve solo sus propias notas; Asesoría Jurídica ve solo las suyas

        atenciones_con_visibilidad.append({
            "atencion": at,
            "puede_ver_notas_detalladas": puede_ver_notas_detalladas,
        })

    # --- Reglas de restricción por área para Recepción ---
    # Recepción no ve estudio socioeconómico ni detalles sensibles de violencia/riesgo
    mostrar_estudio_socioeconomico = area != "Recepción"
    mostrar_detalles_violencia = area != "Recepción"

    return render(
        request,
        "expedientes/detalle.html",
        {
            "expediente": expediente,
            "estudio": estudio if mostrar_estudio_socioeconomico else None,
            "contactos": contactos,
            "agresores": agresores,
            "violencias": violencias,
            "atenciones_con_visibilidad": atenciones_con_visibilidad,
            "canalizaciones": canalizaciones,
            "cierre": cierre,
            "alertas_caso": alertas_caso,
            "area": area,
            "es_direccion": es_direccion,
            "acceso_excepcional_vigente": acceso_excepcional_vigente,
            "fecha_limite_acceso": fecha_limite_acceso,
            "solicitud_vencida": solicitud_vencida,
            "mostrar_detalles_violencia": mostrar_detalles_violencia,
        },
    )
