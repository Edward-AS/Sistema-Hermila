"""
Modelos adicionales del dominio expedientes (tablas 6 y 7 del esquema físico).

Tablas: Violencia_Expediente, Agresor.

managed = False: las tablas ya existen en sistema_hermila.sql.
"""
from django.db import models

from .models import Expediente


class ViolenciaExpediente(models.Model):
    """Tabla 6: Violencia_Expediente (Atributo multivaluado en 1FN - RF-01, RF-13, RN-44)."""

    clave_violencia = models.PositiveIntegerField()
    id_expediente = models.ForeignKey(
        Expediente,
        on_delete=models.DO_NOTHING,
        db_column="id_expediente",
    )
    tipo_violencia = models.CharField(
        max_length=30,
        choices=[
            ("Psicológica", "Psicológica"),
            ("Física", "Física"),
            ("Sexual", "Sexual"),
            ("Económica", "Económica"),
            ("Patrimonial", "Patrimonial"),
            ("Otro", "Otro"),
            ("No especificado / Por determinar", "No especificado / Por determinar"),
        ],
    )
    info_adicional_violencia = models.CharField(max_length=500, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Violencia_Expediente"
        unique_together = (("clave_violencia", "id_expediente"),)
        verbose_name = "Tipo de violencia"
        verbose_name_plural = "Tipos de violencia del expediente"

    def __str__(self):
        return f"{self.tipo_violencia} - Exp. {self.id_expediente_id}"


class Agresor(models.Model):
    """Tabla 7: Agresor (Entidad débil de Expediente - RF-02, RF-13, RN-04, RN-28)."""

    no_agresor = models.PositiveIntegerField()
    id_expediente = models.ForeignKey(
        Expediente,
        on_delete=models.DO_NOTHING,
        db_column="id_expediente",
    )
    nombre_identificador = models.CharField(max_length=150)
    relacion = models.CharField(
        max_length=20,
        choices=[
            ("Pareja", "Pareja"),
            ("Expareja", "Expareja"),
            ("Familiar", "Familiar"),
            ("Conocido", "Conocido"),
            ("Otra relación", "Otra relación"),
        ],
    )
    info_relacion = models.CharField(max_length=250, null=True, blank=True)
    convivencia = models.CharField(max_length=150, null=True, blank=True)
    edad_aproximada = models.PositiveIntegerField(null=True, blank=True)
    domicilio = models.CharField(max_length=250, null=True, blank=True)
    telefono_contacto = models.CharField(max_length=100, null=True, blank=True)
    denuncias_previas = models.TextField(null=True, blank=True)
    antecedentes_amenazas = models.TextField(null=True, blank=True)
    situacion_relevante = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Agresor"
        unique_together = (("no_agresor", "id_expediente"),)
        verbose_name = "Agresor"
        verbose_name_plural = "Agresores"

    def __str__(self):
        return f"{self.nombre_identificador} ({self.relacion}) - Exp. {self.id_expediente_id}"
