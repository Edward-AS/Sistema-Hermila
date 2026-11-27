"""URLs del módulo usuarios (Seguridad, Autenticación y Roles)."""

from django.urls import path
from django.views.generic import RedirectView
from . import views

app_name = "usuarios"

urlpatterns = [
    # Ruta vacía
    path("", RedirectView.as_view(pattern_name="usuarios:dashboard", permanent=False)),
    # Autenticación (RF-19)
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    # Gestión de cuentas y roles (RF-18) — solo Dirección
    path("cuentas/", views.CuentasListView.as_view(), name="cuentas_list"),
    path("cuentas/nueva/", views.CuentaCreateView.as_view(), name="cuenta_create"),
    path("cuentas/<int:pk>/editar/", views.CuentaUpdateView.as_view(), name="cuenta_edit"),
    path("cuentas/<int:pk>/estado/", views.cuenta_cambiar_estado, name="cuenta_estado"),
]
