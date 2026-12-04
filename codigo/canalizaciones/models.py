"""
Modelos del dominio Canalizaciones mapeados a tablas existentes.

Tablas: Canalizacion_Externa, Tipo_Canalizacion.

managed = False: las tablas, restricciones CHECK y triggers ya existen.
"""
from django.db import models

from expedientes.models import Expediente
from usuarios.models import Usuario


class CanalizacionExterna(models.Model):
    """Tabla 10: Canalizacion_Externa (Entidad débil de Expediente - RF-09, RF-13, RN-16)."""

    pk = models.CompositePrimaryKey("no_canalizacion", "id_expediente")
    no_canalizacion = models.PositiveIntegerField()
    id_expediente = models.ForeignKey(
        Expediente,
        on_delete=models.DO_NOTHING,
        db_column="id_expediente",
    )
    id_usuario_solicita = models.ForeignKey(
        Usuario,
        on_delete=models.DO_NOTHING,
        db_column="id_usuario_solicita",
        related_name="canalizaciones_solicitadas",
    )
    fecha_solicitud = models.DateField()
    info_para_institucion = models.TextField(null=True, blank=True)
    observacion_inicial = models.TextField(null=True, blank=True)
    motivo_canalizacion = models.TextField()
    necesidad_especifica = models.CharField(max_length=250)
    institucion_recomendada = models.CharField(max_length=150)
    id_usuario_seguimiento = models.ForeignKey(
        Usuario,
        on_delete=models.DO_NOTHING,
        db_column="id_usuario_seguimiento",
        null=True,
        blank=True,
        related_name="canalizaciones_seguimiento",
    )
    asistencia = models.BooleanField(null=True, blank=True)
    fecha_atencion_externa = models.DateField(null=True, blank=True)
    resultado_canalizacion = models.CharField(
        max_length=40,
        choices=[
            ("Recibió la atención", "Recibió la atención"),
            ("No acudió", "No acudió"),
            ("La institución indicó alguna situación", "La institución indicó alguna situación"),
            ("Otro", "Otro"),
        ],
        null=True,
        blank=True,
    )
    info_adicional_resultado = models.TextField(null=True, blank=True)
    acciones_posteriores = models.TextField(null=True, blank=True)
    observacion_seguimiento = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Canalizacion_Externa"
        verbose_name = "Canalización externa"
        verbose_name_plural = "Canalizaciones externas"

    def __str__(self):
        return f"Canalización {self.no_canalizacion} - Exp. {self.id_expediente_id}"


class TipoCanalizacion(models.Model):
    """Tabla 11: Tipo_Canalizacion (Atributo multivaluado en 1FN - RF-09, RF-13, RN-44)."""

    pk = models.CompositePrimaryKey("id_tipo_canalizacion", "no_canalizacion", "id_expediente")
    id_tipo_canalizacion = models.PositiveIntegerField()
    no_canalizacion = models.PositiveIntegerField()
    id_expediente = models.PositiveIntegerField()
    tipo_canalizacion = models.CharField(
        max_length=54,
        choices=[
            ("Salud", "Salud"),
            ("Seguridad o protección", "Seguridad o protección"),
            ("Procuración de justicia", "Procuración de justicia"),
            ("Asistencia social", "Asistencia social"),
            ("Servicios relacionados con niñas, niños o adolescentes", "Servicios relacionados con niñas, niños o adolescentes"),
            ("Otro", "Otro"),
        ],
    )
    info_adicional_tipo_canalizacion = models.CharField(max_length=500, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Tipo_Canalizacion"
        unique_together = (("no_canalizacion", "id_expediente", "tipo_canalizacion"),)
        verbose_name = "Tipo de canalización"
        verbose_name_plural = "Tipos de canalización"

    def __str__(self):
        return f"{self.tipo_canalizacion} - Can. {self.no_canalizacion}"
