"""Vistas del dominio expedientes (backend base)."""

import re
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone

from .models import (
    Expediente, Mujer, Contacto, EstudioSocioeconomico,
    ViolenciaExpediente, Agresor, CierreExpediente,
)
from seguimiento.models import SeguimientoAtencion
from canalizaciones.models import CanalizacionExterna
from alertas.models import Alerta


TIPOS_VIOLENCIA = [
    "Psicológica", "Física", "Sexual", "Económica",
    "Patrimonial", "Otro", "No especificado / Por determinar",
]


@login_required
def lista_expedientes(request):
    """Listado de expedientes con búsqueda simple (RF-06). Filtro de visibilidad por área en backend (RF-07)."""
    expedientes = Expediente.objects.select_related("id_mujer", "id_usuario_recepcion").all()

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
    """Vista para registro de nuevo caso (RF-01, P-04).

    Solo el área de Recepción puede abrir un expediente nuevo.
    Maneja GET (mostrar formulario) y POST (guardar expediente con validación y transacción).
    """
    area_usuario = getattr(request.user, "tipo_area", None)
    if area_usuario != "Recepción":
        messages.error(
            request,
            "Solo el personal de Recepción puede abrir un expediente nuevo. "
            "Su área no tiene permiso para esta acción."
        )
        return redirect("usuarios:dashboard")

    if request.method == "POST":
        return _procesar_nuevo_expediente(request)

    fecha_hoy = timezone.now().date()
    fecha_hoy_iso = fecha_hoy.strftime("%Y-%m-%d")
    return render(
        request,
        "expedientes/nuevo.html",
        {
            "fecha_hoy": fecha_hoy,
            "fecha_hoy_iso": fecha_hoy_iso,
            "area": area_usuario,
            "tipos_violencia": TIPOS_VIOLENCIA,
        },
    )


def _procesar_nuevo_expediente(request):
    """Procesa la creación de un nuevo expediente con validación y transacción atómica."""
    area_usuario = getattr(request.user, "tipo_area", None)
    if area_usuario != "Recepción":
        messages.error(
            request,
            "Solo el personal de Recepción puede registrar la apertura de un expediente."
        )
        return redirect("usuarios:dashboard")

    nombre_completo = request.POST.get("nombre_completo", "").strip()
    fecha_primera_atencion = request.POST.get("fecha_primera_atencion", "").strip()
    fecha_nacimiento = request.POST.get("fecha_nacimiento", "").strip() or None
    motivo_ayuda = request.POST.get("motivo_ayuda", "").strip()
    curp = request.POST.get("curp", "").strip() or None
    telefono = request.POST.get("telefono", "").strip() or None
    domicilio = request.POST.get("domicilio", "").strip() or None

    tipos_violencia = request.POST.getlist("tipo_violencia")
    info_adicional_violencia = request.POST.get("info_adicional_violencia", "").strip() or None

    riesgo_inicial = request.POST.get("riesgo_inicial", "").strip()
    registrado_por = request.POST.get("registrado_por", "").strip()
    motivos_riesgo_inicial = request.POST.get("motivos_riesgo_inicial", "").strip() or None
    descripcion_sucesos = request.POST.get("descripcion_sucesos", "").strip() or None
    inicio_agresion = request.POST.get("inicio_agresion", "").strip() or None

    errores = []

    if not nombre_completo:
        errores.append("El nombre completo de la mujer es obligatorio.")
    elif re.search(r"\d", nombre_completo):
        errores.append("El nombre completo no puede contener números. Use solo letras.")

    if not fecha_primera_atencion:
        errores.append("La fecha de primera atención es obligatoria.")

    if fecha_nacimiento:
        try:
            from datetime import date as date_cls
            fn = date_cls.fromisoformat(fecha_nacimiento)
            hoy = timezone.now().date()
            if fn > hoy:
                errores.append("La fecha de nacimiento no puede ser futura.")
            edad = hoy.year - fn.year - ((hoy.month, hoy.day) < (fn.month, fn.day))
            if edad < 0 or edad > 120:
                errores.append("La edad calculada a partir de la fecha de nacimiento no es válida.")
        except ValueError:
            errores.append("La fecha de nacimiento tiene un formato inválido.")

    if not motivo_ayuda:
        errores.append("El motivo general de ayuda es obligatorio.")

    if not tipos_violencia:
        errores.append("Debe seleccionar al menos un tipo de violencia.")
    elif "No especificado / Por determinar" in tipos_violencia and len(tipos_violencia) > 1:
        errores.append(
            "La opción 'No especificado / Por determinar' es excluyente y no se puede combinar con otros tipos."
        )
    elif "Otro" in tipos_violencia and not info_adicional_violencia:
        errores.append(
            "Si selecciona 'Otro' en tipo de violencia, debe especificar información adicional."
        )

    if not riesgo_inicial:
        errores.append("La valoración inicial de riesgo es obligatoria.")

    if not registrado_por:
        errores.append("La persona que registra es obligatoria.")

    if telefono and not re.match(r"^(\+[0-9]{1,3})?[0-9]{10}$", telefono):
        errores.append("El teléfono debe tener 10 dígitos numéricos (opcional código de país).")

    if curp and not re.match(r"^[A-Z]{4}[0-9]{6}[HM][A-Z]{5}[A-Z0-9][0-9]$", curp):
        errores.append("La CURP tiene un formato inválido (18 caracteres alfanuméricos).")

    if errores:
        for error in errores:
            messages.error(request, error)
        fecha_hoy = timezone.now().date()
        fecha_hoy_iso = fecha_hoy.strftime("%Y-%m-%d")
        return render(
            request,
            "expedientes/nuevo.html",
            {
                "fecha_hoy": fecha_hoy,
                "fecha_hoy_iso": fecha_hoy_iso,
                "area": area_usuario,
                "datos_capturados": request.POST,
                "tipos_violencia": TIPOS_VIOLENCIA,
            },
        )

    try:
        with transaction.atomic():
            mujer = Mujer.objects.filter(nombre_completo=nombre_completo).first()
            if not mujer:
                mujer = Mujer.objects.create(
                    nombre_completo=nombre_completo,
                    curp=curp,
                    telefono=telefono,
                    domicilio=domicilio,
                    fecha_nacimiento=fecha_nacimiento,
                )
            else:
                cambios = False
                if curp and not mujer.curp:
                    mujer.curp = curp; cambios = True
                if telefono and not mujer.telefono:
                    mujer.telefono = telefono; cambios = True
                if domicilio and not mujer.domicilio:
                    mujer.domicilio = domicilio; cambios = True
                if fecha_nacimiento and not mujer.fecha_nacimiento:
                    mujer.fecha_nacimiento = fecha_nacimiento; cambios = True
                if cambios:
                    mujer.save()

            usuario_recepcion = request.user

            expediente = Expediente.objects.create(
                id_mujer=mujer,
                id_usuario_recepcion=usuario_recepcion,
                motivo_ayuda=motivo_ayuda,
                riesgo_inicial=riesgo_inicial,
                fecha_primera_atencion=fecha_primera_atencion,
                motivos_riesgo_inicial=motivos_riesgo_inicial,
                descripcion_sucesos=descripcion_sucesos,
                estado_caso="Activo",
                inicio_agresion=inicio_agresion,
            )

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

    except IntegrityError as e:
        msg = str(e)
        if "chk_mujer_telefono" in msg:
            messages.error(request, "El teléfono tiene un formato inválido. Debe contener 10 dígitos numéricos.")
        elif "chk_mujer_curp" in msg:
            messages.error(request, "La CURP tiene un formato inválido.")
        elif "uq_mujer_curp" in msg:
            messages.error(request, "La CURP ya está registrada para otra mujer en el sistema.")
        elif "chk_mujer_nombre" in msg:
            messages.error(request, "El nombre completo no puede estar vacío.")
        else:
            messages.error(request, "Error al guardar el expediente en la base de datos. Verifique los datos e intente nuevamente.")
    except Exception as e:
        messages.error(request, "Error al guardar el expediente en la base de datos. Verifique los datos e intente nuevamente.")

    fecha_hoy = timezone.now().date()
    fecha_hoy_iso = fecha_hoy.strftime("%Y-%m-%d")
    return render(
        request,
        "expedientes/nuevo.html",
        {
            "fecha_hoy": fecha_hoy,
            "fecha_hoy_iso": fecha_hoy_iso,
            "area": area_usuario,
            "datos_capturados": request.POST,
            "tipos_violencia": TIPOS_VIOLENCIA,
        },
    )


@login_required
def buscar_duplicados(request):
    """Endpoint JSON local para detectar expedientes previos similares por nombre.
    Retorna coincidencias en Mujer.nombre_completo para el panel lateral de
    'Expedientes previos' en el registro de nuevo caso.
    """
    nombre = request.GET.get("nombre", "").strip()
    if not nombre or len(nombre) < 3:
        return JsonResponse({"coincidencias": []})

    resultados = (
        Mujer.objects
        .filter(nombre_completo__icontains=nombre)
        .select_related()
        .order_by("nombre_completo")[:10]
    )

    coincidencias = []
    for m in resultados:
        edad = None
        if m.fecha_nacimiento:
            hoy = timezone.now().date()
            edad = hoy.year - m.fecha_nacimiento.year - (
                (hoy.month, hoy.day) < (m.fecha_nacimiento.month, m.fecha_nacimiento.day)
            )
        expediente_reciente = Expediente.objects.filter(id_mujer=m).order_by("-id_expediente").first()
        coincidencias.append({
            "id_mujer": m.id_mujer,
            "nombre_completo": m.nombre_completo,
            "curp": m.curp or "—",
            "telefono": m.telefono or "—",
            "fecha_nacimiento": m.fecha_nacimiento.strftime("%d/%m/%Y") if m.fecha_nacimiento else "—",
            "edad": edad or "—",
            "expediente_reciente": expediente_reciente.id_expediente if expediente_reciente else None,
            "estado_expediente": expediente_reciente.estado_caso if expediente_reciente else "—",
        })

    return JsonResponse({"coincidencias": coincidencias})


@login_required
def detalle_expediente(request, pk):
    """Detalle del expediente con pestañas (P-09). Visibilidad filtrada por área y permisos excepcionales vigentes.
    No se muestran nomenclaturas técnicas internas en la interfaz.
    """
    expediente = get_object_or_404(Expediente, id_expediente=pk)
    mujer = expediente.id_mujer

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

    solicitud_vencida = SolicitudAcceso.objects.filter(
        id_expediente=expediente,
        id_usuario=request.user,
        estado="Aprobada",
        fecha_hora_fin_acceso__lte=timezone.now(),
    ).first()

    atenciones_con_visibilidad = []
    for at in atenciones_qs:
        area_atencion = getattr(at.id_usuario, "tipo_area", None)
        puede_ver_notas_detalladas = False

        if acceso_excepcional_vigente:
            puede_ver_notas_detalladas = True
        elif es_direccion:
            puede_ver_notas_detalladas = False
        elif area == area_atencion:
            puede_ver_notas_detalladas = True

        atenciones_con_visibilidad.append({
            "atencion": at,
            "puede_ver_notas_detalladas": puede_ver_notas_detalladas,
        })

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