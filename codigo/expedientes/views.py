"""Vistas del dominio expedientes (backend base)."""

import re
from datetime import date as date_cls
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.db.models import Max
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone

from .models import (
    Expediente, Mujer, Contacto, EstudioSocioeconomico,
    ViolenciaExpediente, Agresor, CierreExpediente,
)
from seguimiento.models import SeguimientoAtencion, TipoAtencion
from canalizaciones.models import CanalizacionExterna, TipoCanalizacion
from alertas.models import Alerta


TIPOS_VIOLENCIA = [
    "Psicológica", "Física", "Sexual", "Económica",
    "Patrimonial", "Otro", "No especificado / Por determinar",
]


def _es_recepcion(usuario):
    return getattr(usuario, "tipo_area", None) == "Recepción"


def _puede_editar_expediente(usuario):
    """Áreas que pueden editar datos de mujer/contacto/agresor/estudio."""
    area = getattr(usuario, "tipo_area", None)
    return area in ("Recepción", "Trabajo Social", "Psicología", "Asesoría Jurídica")


def _puede_registrar_atencion(usuario):
    """Áreas que pueden registrar seguimiento de atención."""
    area = getattr(usuario, "tipo_area", None)
    return area in ("Trabajo Social", "Psicología", "Asesoría Jurídica",
                    "Personal de canalizaciones", "Dirección")


def _puede_registrar_canalizacion(usuario):
    """Áreas que pueden crear canalizaciones."""
    area = getattr(usuario, "tipo_area", None)
    return area == "Trabajo Social"


def _puede_actualizar_canalizacion(usuario):
    """Áreas que pueden actualizar seguimiento de canalización."""
    area = getattr(usuario, "tipo_area", None)
    return area == "Personal de canalizaciones"


def _puede_cerrar_o_reactivar(usuario):
    """Áreas que pueden cerrar/reactivar expedientes."""
    area = getattr(usuario, "tipo_area", None)
    return area in ("Trabajo Social", "Psicología", "Asesoría Jurídica",
                    "Personal de canalizaciones", "Dirección")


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

            # PUNTO 5: Generar alerta automática si riesgo es Alto o Medio
            if riesgo_inicial in ("Alto", "Medio"):
                ultimo = Alerta.objects.filter(id_expediente=expediente).aggregate(
                    Max("no_alerta")
                )["no_alerta__max"] or 0
                Alerta.objects.create(
                    no_alerta=ultimo + 1,
                    id_expediente=expediente,
                    id_usuario_resuelve=None,
                    tipo_alerta="Riesgo elevado",
                    motivo=f"Valoración inicial de riesgo: {riesgo_inicial}. "
                           f"{motivos_riesgo_inicial or 'Sin motivos adicionales.'}",
                    fecha_generacion=timezone.now().date(),
                    estado="Activa",
                    fecha_hora_resolucion=None,
                    accion_resolucion=None,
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
def detalle_expediente(request, pk):
    """Detalle del expediente con pestañas (P-09). Visibilidad filtrada por área y permisos excepcionales vigentes.

    Maneja:
    - GET: mostrar detalle con visibilidad según área.
    - POST: editar datos (Mujer, Contacto, Agresor, EstudioSocioeconomico),
            registrar SeguimientoAtencion + TipoAtencion,
            crear/actualizar CanalizacionExterna,
            cerrar/reactivar expediente.
    """
    expediente = get_object_or_404(Expediente, id_expediente=pk)
    mujer = expediente.id_mujer
    area = getattr(request.user, "tipo_area", None)
    es_direccion = area == "Dirección"
    acceso_excepcional_vigente = False
    fecha_limite_acceso = None

    from accesos_excepcionales.models import SolicitudAcceso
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

    # --- Manejo de POST (acciones de escritura) ---
    if request.method == "POST":
        accion = request.POST.get("accion")

        # ----- CERRAR CASO -----
        if accion == "cerrar_caso":
            if not _puede_cerrar_o_reactivar(request.user):
                messages.error(request, "Su área no tiene permiso para cerrar expedientes.")
                return redirect("expedientes:detalle", pk=pk)
            if expediente.estado_caso == "Cerrado":
                messages.error(request, "El expediente ya está cerrado.")
                return redirect("expedientes:detalle", pk=pk)

            motivo_cierre = request.POST.get("motivo_cierre", "").strip()
            info_adicional_cierre = request.POST.get("info_adicional_cierre", "").strip() or None

            if not motivo_cierre:
                messages.error(request, "El motivo de cierre es obligatorio.")
                return redirect("expedientes:detalle", pk=pk)
            if motivo_cierre in ("Conclusión del seguimiento", "Otra circunstancia") and not info_adicional_cierre:
                messages.error(request, f"Para el motivo '{motivo_cierre}' debe especificar información adicional.")
                return redirect("expedientes:detalle", pk=pk)

            try:
                with transaction.atomic():
                    ultimo = CierreExpediente.objects.filter(id_expediente=expediente).aggregate(
                        Max("no_cierre")
                    )["no_cierre__max"] or 0
                    CierreExpediente.objects.create(
                        no_cierre=ultimo + 1,
                        id_expediente=expediente,
                        id_usuario=request.user,
                        fecha_cierre=timezone.now().date(),
                        motivo_cierre=motivo_cierre,
                        info_adicional_cierre=info_adicional_cierre,
                    )
                    Expediente.objects.filter(id_expediente=expediente.id_expediente).update(
                        estado_caso="Cerrado"
                    )
                    messages.success(request, f"Cierre registrado correctamente. Folio de cierre: #{ultimo + 1}.")
            except Exception as e:
                messages.error(request, "Error al registrar el cierre del expediente.")
            return redirect("expedientes:detalle", pk=pk)

        # ----- REACTIVAR CASO -----
        if accion == "reactivar_caso":
            if not _puede_cerrar_o_reactivar(request.user):
                messages.error(request, "Su área no tiene permiso para reactivar expedientes.")
                return redirect("expedientes:detalle", pk=pk)
            if expediente.estado_caso != "Cerrado":
                messages.error(request, "Solo se pueden reactivar expedientes cerrados.")
                return redirect("expedientes:detalle", pk=pk)

            try:
                with transaction.atomic():
                    Expediente.objects.filter(id_expediente=expediente.id_expediente).update(
                        estado_caso="Activo"
                    )
                    messages.success(request, "Caso reactivado correctamente.")
            except Exception as e:
                messages.error(request, "Error al reactivar el expediente.")
            return redirect("expedientes:detalle", pk=pk)

        # ----- REGISTRAR ATENCIÓN -----
        if accion == "registrar_atencion":
            if not _puede_registrar_atencion(request.user):
                messages.error(request, "Su área no tiene permiso para registrar atenciones.")
                return redirect("expedientes:detalle", pk=pk)
            if expediente.estado_caso == "Cerrado":
                messages.error(request, "No se pueden registrar atenciones en un expediente cerrado.")
                return redirect("expedientes:detalle", pk=pk)

            motivo_atencion = request.POST.get("motivo_atencion", "").strip()
            nivel_riesgo = request.POST.get("nivel_riesgo", "").strip()
            resumen_atencion = request.POST.get("resumen_atencion", "").strip()
            notas_detalladas = request.POST.get("notas_detalladas", "").strip() or None
            resultado = request.POST.get("resultado", "").strip() or None
            observacion_relevante = request.POST.get("observacion_relevante", "").strip() or None
            situacion_actual = request.POST.get("situacion_actual", "").strip() or None
            atencion_pendiente = request.POST.get("atencion_pendiente", "").strip() or None
            tipos_atencion = request.POST.getlist("tipo_atencion")

            if not motivo_atencion or not nivel_riesgo or not resumen_atencion or not tipos_atencion:
                messages.error(request, "Motivo, nivel de riesgo, resumen y tipo de atención son obligatorios.")
                return redirect("expedientes:detalle", pk=pk)

            try:
                with transaction.atomic():
                    ultimo = SeguimientoAtencion.objects.filter(id_expediente=expediente).aggregate(
                        Max("no_atencion")
                    )["no_atencion__max"] or 0
                    nueva_atencion = SeguimientoAtencion.objects.create(
                        no_atencion=ultimo + 1,
                        id_expediente=expediente,
                        id_usuario=request.user,
                        fecha_atencion=timezone.now().date(),
                        motivo_atencion=motivo_atencion,
                        nivel_riesgo=nivel_riesgo,
                        notas_detalladas=notas_detalladas,
                        resumen_atencion=resumen_atencion,
                        resultado=resultado,
                        observacion_relevante=observacion_relevante,
                        situacion_actual=situacion_actual,
                        atencion_pendiente=atencion_pendiente,
                    )

                    for indice, tipo_atencion_val in enumerate(tipos_atencion, start=1):
                        info_adicional_ta = request.POST.get(f"info_adicional_ta_{indice}", "").strip() or None
                        TipoAtencion.objects.create(
                            clave_tipo_atencion=indice,
                            no_atencion=nueva_atencion.no_atencion,
                            id_expediente=expediente.id_expediente,
                            tipo_atencion=tipo_atencion_val,
                            info_adicional=info_adicional_ta,
                        )

                    # Alerta automática si nivel_riesgo es Alto o Medio y no hay alerta activa de riesgo
                    if nivel_riesgo in ("Alto", "Medio"):
                        ya_tiene_alerta = Alerta.objects.filter(
                            id_expediente=expediente,
                            tipo_alerta="Riesgo elevado",
                            estado="Activa",
                        ).exists()
                        if not ya_tiene_alerta:
                            ultimo_alerta = Alerta.objects.filter(id_expediente=expediente).aggregate(
                                Max("no_alerta")
                            )["no_alerta__max"] or 0
                            Alerta.objects.create(
                                no_alerta=ultimo_alerta + 1,
                                id_expediente=expediente,
                                id_usuario_resuelve=None,
                                tipo_alerta="Riesgo elevado",
                                motivo=f"Valoración de riesgo en seguimiento: {nivel_riesgo}. {motivo_atencion}",
                                fecha_generacion=timezone.now().date(),
                                estado="Activa",
                            )

                    messages.success(request, "Atención registrada correctamente.")
            except Exception as e:
                messages.error(request, "Error al registrar la atención.")
            return redirect("expedientes:detalle", pk=pk)

        # ----- CREAR CANALIZACIÓN -----
        if accion == "crear_canalizacion":
            if not _puede_registrar_canalizacion(request.user):
                messages.error(request, "Solo Trabajo Social puede crear solicitudes de canalización.")
                return redirect("expedientes:detalle", pk=pk)
            if expediente.estado_caso == "Cerrado":
                messages.error(request, "No se pueden crear canalizaciones en un expediente cerrado.")
                return redirect("expedientes:detalle", pk=pk)

            institucion_recomendada = request.POST.get("institucion_recomendada", "").strip()
            motivo_canalizacion = request.POST.get("motivo_canalizacion", "").strip()
            necesidad_especifica = request.POST.get("necesidad_especifica", "").strip()
            info_para_institucion = request.POST.get("info_para_institucion", "").strip() or None
            observacion_inicial = request.POST.get("observacion_inicial", "").strip() or None
            tipos_canalizacion = request.POST.getlist("tipo_canalizacion")

            if not institucion_recomendada or not motivo_canalizacion or not necesidad_especifica or not tipos_canalizacion:
                messages.error(request, "Institución recomendada, motivo, necesidad y tipo de canalización son obligatorios.")
                return redirect("expedientes:detalle", pk=pk)

            try:
                with transaction.atomic():
                    ultimo = CanalizacionExterna.objects.filter(id_expediente=expediente).aggregate(
                        Max("no_canalizacion")
                    )["no_canalizacion__max"] or 0
                    canalizacion = CanalizacionExterna.objects.create(
                        no_canalizacion=ultimo + 1,
                        id_expediente=expediente,
                        id_usuario_solicita=request.user,
                        fecha_solicitud=timezone.now().date(),
                        info_para_institucion=info_para_institucion,
                        observacion_inicial=observacion_inicial,
                        motivo_canalizacion=motivo_canalizacion,
                        necesidad_especifica=necesidad_especifica,
                        institucion_recomendada=institucion_recomendada,
                    )

                    for indice, tipo_canalizacion_val in enumerate(tipos_canalizacion, start=1):
                        info_adicional_tc = request.POST.get(f"info_adicional_tc_{indice}", "").strip() or None
                        TipoCanalizacion.objects.create(
                            id_tipo_canalizacion=indice,
                            no_canalizacion=canalizacion.no_canalizacion,
                            id_expediente=expediente.id_expediente,
                            tipo_canalizacion=tipo_canalizacion_val,
                            info_adicional_tipo_canalizacion=info_adicional_tc,
                        )

                    messages.success(request, "Canalización registrada correctamente.")
            except Exception as e:
                messages.error(request, "Error al registrar la canalización.")
            return redirect("expedientes:detalle", pk=pk)

        # ----- ACTUALIZAR CANALIZACIÓN -----
        if accion == "actualizar_canalizacion":
            if not _puede_actualizar_canalizacion(request.user):
                messages.error(request, "Solo Personal de canalizaciones puede actualizar el seguimiento de canalizaciones.")
                return redirect("expedientes:detalle", pk=pk)
            if expediente.estado_caso == "Cerrado":
                messages.error(request, "No se pueden actualizar canalizaciones en un expediente cerrado.")
                return redirect("expedientes:detalle", pk=pk)

            no_canalizacion = request.POST.get("no_canalizacion")
            asistencia = request.POST.get("asistencia")
            fecha_atencion_externa = request.POST.get("fecha_atencion_externa", "").strip() or None
            resultado_canalizacion = request.POST.get("resultado_canalizacion", "").strip() or None
            info_adicional_resultado = request.POST.get("info_adicional_resultado", "").strip() or None
            acciones_posteriores = request.POST.get("acciones_posteriores", "").strip() or None
            observacion_seguimiento = request.POST.get("observacion_seguimiento", "").strip() or None

            try:
                with transaction.atomic():
                    canalizacion = get_object_or_404(
                        CanalizacionExterna,
                        no_canalizacion=no_canalizacion,
                        id_expediente=expediente.id_expediente,
                    )
                    canalizacion.asistencia = (asistencia == "true")
                    canalizacion.fecha_atencion_externa = date_cls.fromisoformat(fecha_atencion_externa) if fecha_atencion_externa else None
                    canalizacion.resultado_canalizacion = resultado_canalizacion or None
                    canalizacion.info_adicional_resultado = info_adicional_resultado
                    canalizacion.acciones_posteriores = acciones_posteriores
                    canalizacion.observacion_seguimiento = observacion_seguimiento
                    canalizacion.save()
                    messages.success(request, "Canalización actualizada correctamente.")
            except Exception as e:
                messages.error(request, "Error al actualizar la canalización.")
            return redirect("expedientes:detalle", pk=pk)

        # ----- EDITAR DATOS DE MUJER / CONTACTO / AGRESOR / ESTUDIO -----
        if accion == "editar_datos_mujer":
            if not _puede_editar_expediente(request.user):
                messages.error(request, "Su área no tiene permiso para editar datos de este expediente.")
                return redirect("expedientes:detalle", pk=pk)
            if expediente.estado_caso == "Cerrado":
                messages.error(request, "No se pueden editar datos de un expediente cerrado.")
                return redirect("expedientes:detalle", pk=pk)

            nombre_completo = request.POST.get("nombre_completo", "").strip()
            fecha_nacimiento = request.POST.get("fecha_nacimiento", "").strip() or None
            curp = request.POST.get("curp", "").strip() or None
            telefono = request.POST.get("telefono", "").strip() or None
            domicilio = request.POST.get("domicilio", "").strip() or None

            if not nombre_completo:
                messages.error(request, "El nombre completo es obligatorio.")
                return redirect("expedientes:detalle", pk=pk)

            try:
                with transaction.atomic():
                    mujer.nombre_completo = nombre_completo
                    if fecha_nacimiento:
                        mujer.fecha_nacimiento = date_cls.fromisoformat(fecha_nacimiento)
                    if curp:
                        mujer.curp = curp
                    if telefono:
                        mujer.telefono = telefono
                    if domicilio:
                        mujer.domicilio = domicilio
                    mujer.save()
                    messages.success(request, "Datos de la mujer actualizados correctamente.")
            except Exception as e:
                messages.error(request, "Error al actualizar los datos de la mujer.")
            return redirect("expedientes:detalle", pk=pk)

        # ----- EDITAR CONTACTO -----
        if accion == "editar_contacto":
            if not _puede_editar_expediente(request.user):
                messages.error(request, "Su área no tiene permiso para editar contactos de este expediente.")
                return redirect("expedientes:detalle", pk=pk)
            if expediente.estado_caso == "Cerrado":
                messages.error(request, "No se pueden editar contactos en un expediente cerrado.")
                return redirect("expedientes:detalle", pk=pk)

            no_contacto = request.POST.get("no_contacto")
            nombre = request.POST.get("nombre", "").strip()
            parentesco = request.POST.get("parentesco", "").strip()
            telefono_contacto = request.POST.get("telefono_contacto", "").strip() or None
            contacto_secundario = request.POST.get("contacto_secundario", "").strip() or None
            observacion_referencia = request.POST.get("observacion_referencia", "").strip() or None

            if not nombre or not parentesco or not telefono_contacto:
                messages.error(request, "Nombre, parentesco y teléfono son obligatorios.")
                return redirect("expedientes:detalle", pk=pk)
            if parentesco in ("Familiar", "Conocido", "Otra relación") and not observacion_referencia:
                messages.error(request, f"Para la relación '{parentesco}' debe especificar la información adicional (observación/referencia).")
                return redirect("expedientes:detalle", pk=pk)

            try:
                with transaction.atomic():
                    contacto = get_object_or_404(
                        Contacto,
                        no_contacto=no_contacto,
                        id_mujer=mujer.id_mujer,
                    )
                    contacto.nombre = nombre
                    contacto.parentesco = parentesco
                    contacto.telefono = telefono_contacto
                    contacto.contacto_secundario = contacto_secundario
                    contacto.observacion_referencia = observacion_referencia
                    contacto.save()
                    messages.success(request, "Contacto actualizado correctamente.")
            except Exception as e:
                messages.error(request, "Error al actualizar el contacto.")
            return redirect("expedientes:detalle", pk=pk)

        # ----- EDITAR AGRESOR -----
        if accion == "editar_agresor":
            if not _puede_editar_expediente(request.user):
                messages.error(request, "Su área no tiene permiso para editar agresores de este expediente.")
                return redirect("expedientes:detalle", pk=pk)
            if expediente.estado_caso == "Cerrado":
                messages.error(request, "No se pueden editar agresores en un expediente cerrado.")
                return redirect("expedientes:detalle", pk=pk)

            no_agresor = request.POST.get("no_agresor")
            nombre_identificador = request.POST.get("nombre_identificador", "").strip()
            relacion = request.POST.get("relacion", "").strip()
            info_relacion = request.POST.get("info_relacion", "").strip() or None
            convivencia = request.POST.get("convivencia", "").strip() or None
            edad_aproximada = request.POST.get("edad_aproximada", "").strip() or None
            domicilio_agresor = request.POST.get("domicilio_agresor", "").strip() or None
            telefono_contacto_agresor = request.POST.get("telefono_contacto_agresor", "").strip() or None
            denuncias_previas = request.POST.get("denuncias_previas", "").strip() or None
            antecedentes_amenazas = request.POST.get("antecedentes_amenazas", "").strip() or None
            situacion_relevante = request.POST.get("situacion_relevante", "").strip() or None

            if not nombre_identificador or not relacion:
                messages.error(request, "Nombre identificador y relación son obligatorios.")
                return redirect("expedientes:detalle", pk=pk)
            if relacion in ("Familiar", "Conocido", "Otra relación") and not info_relacion:
                messages.error(request, f"Para la relación '{relacion}' debe especificar información adicional (info_relacion).")
                return redirect("expedientes:detalle", pk=pk)

            try:
                with transaction.atomic():
                    agresor = get_object_or_404(
                        Agresor,
                        no_agresor=no_agresor,
                        id_expediente=expediente.id_expediente,
                    )
                    agresor.nombre_identificador = nombre_identificador
                    agresor.relacion = relacion
                    agresor.info_relacion = info_relacion
                    agresor.convivencia = convivencia
                    agresor.edad_aproximada = int(edad_aproximada) if edad_aproximada else None
                    agresor.domicilio = domicilio_agresor
                    agresor.telefono_contacto = telefono_contacto_agresor
                    agresor.denuncias_previas = denuncias_previas
                    agresor.antecedentes_amenazas = antecedentes_amenazas
                    agresor.situacion_relevante = situacion_relevante
                    agresor.save()
                    messages.success(request, "Agresor actualizado correctamente.")
            except Exception as e:
                messages.error(request, "Error al actualizar el agresor.")
            return redirect("expedientes:detalle", pk=pk)

        # ----- EDITAR ESTUDIO SOCIOECONÓMICO -----
        if accion == "editar_estudio":
            if not _puede_editar_expediente(request.user):
                messages.error(request, "Su área no tiene permiso para editar estudios socioeconómicos.")
                return redirect("expedientes:detalle", pk=pk)
            if expediente.estado_caso == "Cerrado":
                messages.error(request, "No se pueden editar estudios socioeconómicos en un expediente cerrado.")
                return redirect("expedientes:detalle", pk=pk)

            no_estudio = request.POST.get("no_estudio")
            situacion_laboral = request.POST.get("situacion_laboral", "").strip()
            tipo_actividad_economica = request.POST.get("tipo_actividad_economica", "").strip() or None
            dependencia_economica = request.POST.get("dependencia_economica", "").strip() or None
            fuente_ingresos = request.POST.get("fuente_ingresos", "").strip() or None
            cantidad_ingresos = request.POST.get("cantidad_ingresos", "").strip() or None
            dependientes = request.POST.get("dependientes", "").strip() or None
            gastos_responsabilidades = request.POST.get("gastos_responsabilidades", "").strip() or None
            circunstancias_familiares_sociales = request.POST.get("circunstancias_familiares_sociales", "").strip() or None
            necesidades_identificadas = request.POST.get("necesidades_identificadas", "").strip()
            condiciones_vivienda = request.POST.get("condiciones_vivienda", "").strip() or None
            situacion_economica = request.POST.get("situacion_economica", "").strip()

            if not situacion_laboral or not necesidades_identificadas or not situacion_economica:
                messages.error(request, "Situación laboral, necesidades identificadas y situación económica son obligatorios.")
                return redirect("expedientes:detalle", pk=pk)

            try:
                with transaction.atomic():
                    estudio = get_object_or_404(
                        EstudioSocioeconomico,
                        no_estudio=no_estudio,
                        id_mujer=mujer.id_mujer,
                    )
                    estudio.situacion_laboral = situacion_laboral
                    estudio.tipo_actividad_economica = tipo_actividad_economica
                    estudio.dependencia_economica = dependencia_economica
                    estudio.fuente_ingresos = fuente_ingresos
                    estudio.cantidad_ingresos = float(cantidad_ingresos) if cantidad_ingresos else None
                    estudio.dependientes = dependientes
                    estudio.gastos_responsabilidades = gastos_responsabilidades
                    estudio.circunstancias_familiares_sociales = circunstancias_familiares_sociales
                    estudio.necesidades_identificadas = necesidades_identificadas
                    estudio.condiciones_vivienda = condiciones_vivienda
                    estudio.situacion_economica = situacion_economica
                    estudio.save()
                    messages.success(request, "Estudio socioeconómico actualizado correctamente.")
            except Exception as e:
                messages.error(request, "Error al actualizar el estudio socioeconómico.")
            return redirect("expedientes:detalle", pk=pk)

        # Si no se reconoció la acción
        messages.error(request, "Acción no reconocida.")
        return redirect("expedientes:detalle", pk=pk)

    # --- GET: mostrar detalle ---
    estudio = EstudioSocioeconomico.objects.filter(id_mujer=mujer).order_by("-no_estudio").first()
    contactos = Contacto.objects.filter(id_mujer=mujer)
    agresores = Agresor.objects.filter(id_expediente=expediente)
    violencias = ViolenciaExpediente.objects.filter(id_expediente=expediente)
    atenciones_qs = SeguimientoAtencion.objects.filter(id_expediente=expediente).select_related("id_usuario").order_by("fecha_atencion", "no_atencion")
    canalizaciones = CanalizacionExterna.objects.filter(id_expediente=expediente).select_related("id_usuario_solicita", "id_usuario_seguimiento")
    cierre = CierreExpediente.objects.filter(id_expediente=expediente).order_by("-no_cierre").first()
    alertas_caso = Alerta.objects.filter(id_expediente=expediente, estado="Activa")

    # Procesar atenciones con visibilidad por registro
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


@login_required
def buscar_duplicados(request):
    """Endpoint JSON local para detectar expedientes previos similares por nombre."""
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