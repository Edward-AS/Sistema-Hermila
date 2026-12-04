"""
Modelos del dominio Alertas mapeados a tablas existentes.

Tablas: Alerta.

managed = False: la tabla, restricciones CHECK y triggers ya existen.
"""
from django.db import models

from expedientes.models import Expediente
from usuarios.models import Usuario


class Alerta(models.Model):
    """Tabla 12: Alerta (Entidad débil de Expediente - RF-10, RF-17)."""
    
    pk = models.CompositePrimaryKey("no_alerta", "id_expediente")
    no_alerta = models.PositiveIntegerField()
    id_expediente = models.ForeignKey(
        Expediente,
        on_delete=models.DO_NOTHING,
        db_column="id_expediente",
    )
    id_usuario_resuelve = models.ForeignKey(
        Usuario,
        on_delete=models.DO_NOTHING,
        db_column="id_usuario_resuelve",
        null=True,
        blank=True,
    )
    tipo_alerta = models.CharField(
        max_length=30,
        choices=[
            ("Riesgo elevado", "Riesgo elevado"),
            ("Caso pendiente de atención", "Caso pendiente de atención"),
        ],
    )
    motivo = models.TextField()
    fecha_generacion = models.DateField()
    estado = models.CharField(
        max_length=20,
        choices=[
            ("Activa", "Activa"),
            ("Atendida/Resuelta", "Atendida/Resuelta"),
        ],
        default="Activa",
    )
    fecha_hora_resolucion = models.DateTimeField(null=True, blank=True)
    accion_resolucion = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Alerta"
        unique_together = (("no_alerta", "id_expediente"),)
        verbose_name = "Alerta"
        verbose_name_plural = "Alertas de riesgo y casos pendientes"

    def __str__(self):
        return f"Alerta {self.no_alerta} ({self.tipo_alerta}) - Exp. {self.id_expediente_id}"
