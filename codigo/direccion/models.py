"""
Modelos del dominio Dirección mapeados a tablas existentes.

Tablas: Accion_Especial.

managed = False: la tabla, restricciones CHECK y triggers ya existen.
"""
from django.db import models

from expedientes.models import Expediente
from usuarios.models import Usuario


class AccionEspecial(models.Model):
    """Tabla 15: Accion_Especial (Entidad débil de Expediente - RF-11, PRO-11)."""

    pk = models.CompositePrimaryKey("no_accion", "id_expediente")
    no_accion = models.PositiveIntegerField()
    id_expediente = models.ForeignKey(
        Expediente,
        on_delete=models.DO_NOTHING,
        db_column="id_expediente",
    )
    id_usuario_direccion = models.ForeignKey(
        Usuario,
        on_delete=models.DO_NOTHING,
        db_column="id_usuario_direccion",
    )
    fecha_hora_accion = models.DateTimeField()
    tipo_accion = models.CharField(
        max_length=61,
        choices=[
            ("Autorizar una acción excepcional", "Autorizar una acción excepcional"),
            ("Coordinar la intervención de recursos del Instituto", "Coordinar la intervención de recursos del Instituto"),
            ("Dar instrucciones para la atención de una situación de riesgo", "Dar instrucciones para la atención de una situación de riesgo"),
            ("Autorizar el cierre excepcional de un caso", "Autorizar el cierre excepcional de un caso"),
        ],
    )
    descripcion_instruccion = models.TextField()
    observacion_supervision = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Accion_Especial"
        verbose_name = "Acción especial de Dirección"
        verbose_name_plural = "Acciones especiales de Dirección"

    def __str__(self):
        return f"Acción {self.no_accion} ({self.tipo_accion}) - Exp. {self.id_expediente_id}"
