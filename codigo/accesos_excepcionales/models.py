"""
Modelos del dominio Accesos Excepcionales mapeados a tablas existentes.

Tablas: Solicitud_Acceso.

managed = False: la tabla, restricciones CHECK y triggers ya existen.
"""
from django.db import models

from expedientes.models import Expediente
from usuarios.models import Usuario


class SolicitudAcceso(models.Model):
    """Tabla 14: Solicitud_Acceso (Entidad débil de Expediente - RF-07, RF-15)."""

    pk = models.CompositePrimaryKey("no_solicitud", "id_expediente")
    no_solicitud = models.PositiveIntegerField()
    id_expediente = models.ForeignKey(
        Expediente,
        on_delete=models.DO_NOTHING,
        db_column="id_expediente",
    )
    id_usuario = models.ForeignKey(
        Usuario,
        on_delete=models.DO_NOTHING,
        db_column="id_usuario",
        related_name="solicitudes_acceso",
    )
    motivo_solicitud = models.TextField()
    fecha_hora_solicitud = models.DateTimeField()
    info_solicitada = models.CharField(max_length=150)
    observacion_adicional = models.TextField(null=True, blank=True)
    estado = models.CharField(
        max_length=15,
        choices=[
            ("Pendiente", "Pendiente"),
            ("Aprobada", "Aprobada"),
            ("Rechazada", "Rechazada"),
        ],
        default="Pendiente",
    )
    id_usuario_direccion = models.ForeignKey(
        Usuario,
        on_delete=models.DO_NOTHING,
        db_column="id_usuario_direccion",
        null=True,
        blank=True,
        related_name="solicitudes_evaluadas",
    )
    motivo_decision = models.TextField(null=True, blank=True)
    fecha_hora_decision = models.DateTimeField(null=True, blank=True)
    periodo_autorizado = models.CharField(max_length=50, null=True, blank=True)
    fecha_hora_fin_acceso = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Solicitud_Acceso"
        verbose_name = "Solicitud de acceso excepcional"
        verbose_name_plural = "Solicitudes de acceso excepcional"

    def __str__(self):
        return f"Solicitud {self.no_solicitud} ({self.estado}) - Exp. {self.id_expediente_id}"
