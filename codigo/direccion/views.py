"""Vistas del dominio Dirección (RF-11, RF-12, RF-18) — solo Dirección / Coordinación."""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render


def direccion_requerida(view_func):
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
    """Panel de Dirección: instrucciones, acciones especiales y acceso a reportes."""
    return render(request, "direccion/panel.html", {"usuario": request.user})
