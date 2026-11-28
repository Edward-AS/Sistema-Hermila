"""
Vistas del módulo de Seguridad, Autenticación y Roles.

Implementa:
- RF-19: inicio y cierre de sesión (con confirmación explícita al cerrar).
- RF-18: gestión de cuentas, roles y estados (solo Dirección).
- RF-07 / RF-14 / RF-15: filtrado de visibilidad y permisos por área.
"""

from functools import wraps

from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, UpdateView

from .forms import LoginForm, UsuarioForm
from .models import Usuario


def login_view(request):
    """Pantalla de inicio de sesión (RF-19, P-01).

    Valida credenciales contra la tabla Usuario; deniega acceso si la cuenta
    está inactiva. Sin cuentas de demostración.
    """
    if request.user.is_authenticated:
        return redirect("usuarios:dashboard")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            user.estado_sesion = "Activa"
            user.save(update_fields=["estado_sesion"])
            request.session["last_activity"] = timezone.now().isoformat()
            messages.success(request, f"Bienvenido/a, {user.nombre_empleado}.")
            return redirect("usuarios:dashboard")
        messages.error(
            request,
            "Credenciales incorrectas o cuenta inactiva. Verifique sus datos o "
            "consulte a Dirección si su cuenta fue suspendida.",
        )
    else:
        form = LoginForm(request)

    return render(request, "usuarios/login.html", {"form": form})


def logout_view(request):
    """Cierre de sesión con confirmación explícita (RF-19, RN-43, P-01).

    Si el usuario confirma, se invalida la sesión y se vuelve a autenticación.
    Si cancela, se mantiene la sesión activa.
    """
    if not request.user.is_authenticated:
        return redirect("usuarios:login")

    if request.method == "POST":
        confirmar = request.POST.get("confirmar") == "0"
        if not confirmar:
            request.user.estado_sesion = "Inactiva"
            request.user.save(update_fields=["estado_sesion"])
            auth_logout(request)
            messages.info(request, "Sesión cerrada correctamente.")
            return redirect("usuarios:login")
        messages.info(request, "Se canceló el cierre de sesión. La sesión continúa activa.")
        return redirect(request.POST.get("next", "usuarios:dashboard"))

    return render(
        request,
        "usuarios/logout_confirm.html",
        {"next": request.GET.get("next", "usuarios:dashboard")},
    )


@login_required
def dashboard(request):
    """Panel principal (Dashboard) filtrado por área (RF-07, P-02).

    Muestra indicadores y alertas activas priorizadas por riesgo (RN-45).
    """
    area = getattr(request.user, "tipo_area", None)
    es_direccion = area == "Dirección"

    # Contexto base; en Fase 2 se llenan con consultas reales a los modelos.
    expedientes_activos = Usuario.objects.filter(tipo_area=area).count() if area else 0  # placeholder
    contexto = {
        "usuario": request.user,
        "area": area,
        "area_permisos": getattr(request, "area_permisos", {}),
        "es_direccion": es_direccion,
        "puede_gestionar_usuarios": es_direccion,
        # Indicadores (placeholder hasta consultas reales en Fase 2)
        "alertas_activas": 0,
        "casos_inactivos": 0,
        "expedientes_activos": 0,
        "instrucciones_pendientes": 0,
        # Lista de alertas para el panel priorizado
        "alertas": [],
    }
    return render(request, "usuarios/dashboard.html", contexto)


# ---------------------------------------------------------------------------
# Gestión de cuentas y roles (RF-18) — solo Dirección / Coordinación
# ---------------------------------------------------------------------------
def direccion_requerida(view_func):
    """Decorador que restringe acceso a usuarios con rol Dirección."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("usuarios:login")
        if getattr(request.user, "tipo_area", None) != "Dirección":
            raise PermissionDenied(
                "Solo el personal de Dirección puede acceder a este módulo."
            )
        return view_func(request, *args, **kwargs)

    return _wrapped


@method_decorator([login_required, direccion_requerida], name="dispatch")
class CuentasListView(ListView):
    """Listado de cuentas de personal (RF-18, P-08)."""

    model = Usuario
    template_name = "usuarios/cuentas_list.html"
    context_object_name = "cuentas"
    paginate_by = 20

    def get_queryset(self):
        queryset = Usuario.objects.all().order_by("nombre_empleado")
        q = self.request.GET.get("q")
        if q:
            queryset = queryset.filter(
                Q(nombre_empleado__icontains=q) | Q(email__icontains=q)
            )
        return queryset


@method_decorator([login_required, direccion_requerida], name="dispatch")
class CuentaCreateView(View):
    """Creación de nueva cuenta de personal (RF-18, CU-18)."""

    def get(self, request):
        form = UsuarioForm()
        return render(request, "usuarios/cuenta_form.html", {"form": form, "accion": "Crear"})

    def post(self, request):
        form = UsuarioForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Cuenta creada correctamente.")
            return redirect("usuarios:cuentas_list")
        return render(request, "usuarios/cuenta_form.html", {"form": form, "accion": "Crear"})


@method_decorator([login_required, direccion_requerida], name="dispatch")
class CuentaUpdateView(UpdateView):
    """Edición de cuenta y cambio de rol/estado (RF-18, CU-18)."""

    model = Usuario
    form_class = UsuarioForm
    template_name = "usuarios/cuenta_form.html"
    pk_url_kwarg = "pk"
    context_object_name = "cuenta"

    def get_success_url(self):
        messages.success(self.request, "Cuenta actualizada correctamente.")
        return reverse("usuarios:cuentas_list")

    def form_valid(self, form):
        if form.has_changed() and "estado_cuenta" in form.changed_data:
            form.instance.fecha_hora_mod_estado = timezone.now()
        return super().form_valid(form)


@login_required
@direccion_requerida
def cuenta_cambiar_estado(request, pk):
    """Activa/inactiva una cuenta (suspender sin borrar, RF-18, RN-40)."""
    try:
        cuenta = Usuario.objects.get(pk=pk)
    except Usuario.DoesNotExist:
        messages.error(request, "La cuenta no existe.")
        return redirect("usuarios:cuentas_list")

    if request.method == "POST":
        nuevo_estado = request.POST.get("estado_cuenta")
        if nuevo_estado in ("Activa", "Inactiva"):
            cuenta.estado_cuenta = nuevo_estado
            cuenta.fecha_hora_mod_estado = timezone.now()
            if nuevo_estado == "Inactiva":
                cuenta.estado_sesion = "Inactiva"
            cuenta.save()
            messages.success(
                request,
                f"Cuenta de {cuenta.nombre_empleado} cambiada a '{nuevo_estado}'.",
            )
        else:
            messages.error(request, "Estado no válido.")
        return redirect("usuarios:cuentas_list")

    return render(request, "usuarios/cuenta_estado.html", {"cuenta": cuenta})
