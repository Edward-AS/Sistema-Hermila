"""Configuración raíz de URLs del Sistema Hermila.

Se incluyen las URLs de cada aplicación modular por dominio funcional.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Módulo de Seguridad, Autenticación y Roles (RF-07, RF-14, RF-15, RF-18, RF-19)
    path("", include("usuarios.urls")),
    # Gestión y apertura de expedientes (RF-01, RF-02, RF-03, RF-04, RF-05, RF-06, RF-08)
    path("expedientes/", include("expedientes.urls")),
    # Seguimiento de atención y seguimiento (RF-04)
    path("seguimiento/", include("seguimiento.urls")),
    # Gestión de canalizaciones (RF-09)
    path("canalizaciones/", include("canalizaciones.urls")),
    # Alertas de riesgo y casos pendientes (RF-10, RF-17)
    path("alertas/", include("alertas.urls")),
    # Dirección / Coordinación (RF-11, RF-12, RF-18)
    path("direccion/", include("direccion.urls")),
    # Accesos excepcionales (RF-15)
    path("accesos-excepcionales/", include("accesos_excepcionales.urls")),
]
