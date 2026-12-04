"""
Modelos del dominio Seguimiento de atención mapeados a tablas existentes.

Tablas: Seguimiento_Atencion, Tipo_Atencion.

managed = False: las tablas, restricciones CHECK y triggers ya existen.
"""
from django.db import models

from expedientes.models import Expediente
from usuarios.models import Usuario


class SeguimientoAtencion(models.Model):
    """Tabla 8: Seguimiento_Atencion (Entidad débil de Expediente - RF-04, RF-07, RF-13)."""

    pk = models.CompositePrimaryKey("no_atencion", "id_expediente")
    no_atencion = models.PositiveIntegerField()
    id_expediente = models.ForeignKey(
        Expediente,
        on_delete=models.DO_NOTHING,
        db_column="id_expediente",
    )
    id_usuario = models.ForeignKey(
        Usuario,
        on_delete=models.DO_NOTHING,
        db_column="id_usuario",
    )
    fecha_atencion = models.DateField()
    motivo_atencion = models.CharField(max_length=250)
    nivel_riesgo = models.CharField(
        max_length=30,
        choices=[
            ("Bajo", "Bajo"),
            ("Medio", "Medio"),
            ("Alto", "Alto"),
            ("No valorado / Por determinar", "No valorado / Por determinar"),
        ],
    )
    notas_detalladas = models.TextField(null=True, blank=True)  # confidencial por área
    resumen_atencion = models.TextField()  # visible para otras áreas
    resultado = models.TextField(null=True, blank=True)
    observacion_relevante = models.TextField(null=True, blank=True)
    situacion_actual = models.TextField(null=True, blank=True)
    atencion_pendiente = models.CharField(max_length=250, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Seguimiento_Atencion"
        verbose_name = "Atención / seguimiento"
        verbose_name_plural = "Historial de atenciones y seguimiento"

    def __str__(self):
        return f"Atención {self.no_atencion} - Exp. {self.id_expediente_id}"


class TipoAtencion(models.Model):
    """Tabla 9: Tipo_Atencion (Atributo multivaluado en 1FN - RF-04, RF-13, RN-44)."""

    pk = models.CompositePrimaryKey("clave_tipo_atencion", "no_atencion", "id_expediente")
    clave_tipo_atencion = models.PositiveIntegerField()
    no_atencion = models.PositiveIntegerField()
    id_expediente = models.PositiveIntegerField()
    tipo_atencion = models.CharField(
        max_length=20,
        choices=[
            ("Psicológica", "Psicológica"),
            ("Jurídica", "Jurídica"),
            ("Trabajo social", "Trabajo social"),
            ("Orientación", "Orientación"),
            ("Acompañamiento", "Acompañamiento"),
            ("Otro", "Otro"),
        ],
    )
    info_adicional = models.CharField(max_length=500, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Tipo_Atencion"
        unique_together = (("no_atencion", "id_expediente", "tipo_atencion"),)
        verbose_name = "Tipo de atención"
        verbose_name_plural = "Tipos de atención"

    def __str__(self):
        return f"{self.tipo_atencion} - Atención {self.no_atencion}"
