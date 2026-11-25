"""
Middleware de control de inactividad de sesión.

Implementa SEG-06 / RF-19: tras 45 minutos consecutivos sin interacción del
usuario (sin peticiones al servidor), se invalida la sesión y se redirige al
pantalla de autenticación, mostrando un aviso previo.
"""
import logging
from datetime import datetime, timedelta

from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)

# Rutas que no deben disparar el temporizador ni redirigir por inactividad.
RUTAS_EXCLUIDAS = {
    "/accounts/login/",
    "/accounts/logout/",
    "/admin/login/",
    "/admin/logout/",
}


class InactividadSesionMiddleware(MiddlewareMixin):
    """Cierra la sesión automáticamente tras INACTIVIDAD_MAX_MINUTOS (45 min)."""

    def process_request(self, request):
        # Solo aplica a usuarios autenticados.
        if not request.user or not request.user.is_authenticated:
            return None

        ruta = request.path_info

        # No controlar rutas de autenticación ni admin de login.
        if ruta in RUTAS_EXCLUIDAS or ruta.startswith("/admin/"):
            return None

        ahora = datetime.now()
        ultima_actividad_raw = request.session.get("last_activity")

        # Inicializar marca de actividad si no existe.
        if ultima_actividad_raw is None:
            request.session["last_activity"] = ahora.isoformat()
            request.session.modified = True
            return None

        try:
            ultima_actividad = datetime.fromisoformat(ultima_actividad_raw)
        except (ValueError, TypeError):
            request.session["last_activity"] = ahora.isoformat()
            request.session.modified = True
            return None

        limite = timedelta(minutes=settings.INACTIVIDAD_MAX_MINUTOS)
        transcurrido = ahora - ultima_actividad

        if transcurrido > limite:
            # Sesión expirada por inactividad: invalidar y redirigir a login.
            try:
                request.session.flush()
            except Exception:  # pragma: no cover - defensivo
                logger.exception("Error al cerrar sesión por inactividad.")
            request.session["inactividad_expirada"] = True
            login_url = reverse("usuarios:login")
            return redirect(login_url)

        # Actualizar marca de actividad en cada petición válida.
        request.session["last_activity"] = ahora.isoformat()
        request.session.modified = True
        return None
