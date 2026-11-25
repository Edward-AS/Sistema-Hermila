"""Vistas del dominio Dirección (RF-11, RF-12) — solo Dirección / Coordinación."""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render


def direccion_requerida(view_func):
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
    """Panel de Dirección: instrucciones, acciones especiales y casos prioritarios (RF-11)."""
    return render(
        request,
        "direccion/panel.html",
        {
            "usuario": request.user,
            "casos_prioritarios": [],   # placeholder Fase 2
            "instrucciones_emitidas": [],  # placeholder Fase 2
        },
    )


@login_required
@direccion_requerida
def reportes_estadisticos(request):
    """Módulo de reportes y estadísticas generales (RF-12, P-07)."""
    return render(
        request,
        "direccion/reportes.html",
        {
            "usuario": request.user,
            "total_casos": 0,
            "casos_activos": 0,
            "casos_cerrados": 0,
            "casos_canalizados": 0,
        },
    )
