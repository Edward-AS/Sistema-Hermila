"""Registro del modelo Usuario en el admin de Django (solo Dirección)."""

from django.contrib import admin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = (
        "nombre_empleado",
        "email",
        "tipo_area",
        "estado_cuenta",
        "estado_sesion",
        "fecha_hora_mod_estado",
    )
    list_filter = ("tipo_area", "estado_cuenta", "estado_sesion")
    search_fields = ("nombre_empleado", "email")
    ordering = ("nombre_empleado",)
    readonly_fields = ("fecha_hora_mod_estado",)

    def has_module_permission(self, request):
        return (
            request.user.is_authenticated
            and getattr(request.user, "tipo_area", None) == "Dirección"
        )
