"""
Middleware de visibilidad por área (RF-07).

Expone en request.area_permisos un resumen de los permisos de lectura y
escritura del usuario autenticado según su tipo_area, para que las vistas y
templates filtren la información sensible de forma automática.
"""
from django.utils.deprecation import MiddlewareMixin

# Mapa de áreas y qué secciones confidenciales pueden leer.
# Cada área declara las secciones que puede VER (lectura).
SECCIONES_LEIBLES_POR_AREA = {
    "Recepción": {
        "datos_generales", "estado_caso", "nivel_riesgo", "alertas",
        "historial_resumen", "seguimiento_basico",
    },
    "Trabajo Social": {
        "datos_generales", "estado_caso", "nivel_riesgo", "alertas",
        "historial_resumen", "seguimiento_basico",
        "informacion_socioeconomica", "canalizaciones",
    },
    "Psicología": {
        "datos_generales", "estado_caso", "nivel_riesgo", "alertas",
        "historial_resumen", "seguimiento_basico",
        "notas_clinicas_propias", "resumen_atencion",
    },
    "Asesoría Jurídica": {
        "datos_generales", "estado_caso", "nivel_riesgo", "alertas",
        "historial_resumen", "seguimiento_basico",
        "detalles_juridicos",
    },
    "Personal de canalizaciones": {
        "datos_generales", "estado_caso", "nivel_riesgo", "alertas",
        "historial_resumen", "seguimiento_basico",
        "canalizaciones",
    },
    "Dirección": {
        "datos_generales", "estado_caso", "nivel_riesgo", "alertas",
        "historial_resumen", "seguimiento_basico",
        "informacion_socioeconomica", "canalizaciones",
        "notas_clinicas_propias", "detalles_juridicos",
        "todas_las_secciones", "acciones_especiales",
    },
}

# Secciones que cada área puede EDITAR (protección de edición cruzada, RF-14).
SECCIONES_EDITABLES_POR_AREA = {
    "Recepción": {"datos_iniciales_contacto", "motivo_ayuda", "riesgo_inicial"},
    "Trabajo Social": {"informacion_socioeconomica", "solicitud_canalizacion"},
    "Psicología": {"notas_clinicas_propias", "valoracion_riesgo_psicologica"},
    "Asesoría Jurídica": {"detalles_juridicos", "seguimiento_juridico"},
    "Personal de canalizaciones": {"seguimiento_canalizacion"},
    "Dirección": {"instrucciones_administrativas", "cierre_excepcional"},
}


class VisibilidadPorAreaMiddleware(MiddlewareMixin):
    """Agrega request.area_permisos con los secciones leibles/editables del área."""

    def process_request(self, request):
        request.area_permisos = {"leer": set(), "editar": set(), "area": None}

        if not request.user or not request.user.is_authenticated:
            return None

        area = getattr(request.user, "tipo_area", None)
        if not area:
            return None

        request.area_permisos["area"] = area
        request.area_permisos["leer"] = set(
            SECCIONES_LEIBLES_POR_AREA.get(area, set())
        )
        request.area_permisos["editar"] = set(
            SECCIONES_EDITABLES_POR_AREA.get(area, set())
        )
        return None
