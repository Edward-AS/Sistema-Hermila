"""
Modelos del dominio Expedientes mapeados a las tablas existentes en MySQL.

Tablas: Mujer, Contacto, Estudio_Socioeconomico, Expediente, Cierre_Expediente.

managed = False: las tablas, restricciones CHECK, ENUM, llaves foráneas y
triggers ya existen en sistema_hermila.sql. Django no las crea ni altera.
"""
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from usuarios.models import Usuario


class Mujer(models.Model):
    """Tabla 2: Mujer (Entidad fuerte - RF-01, RF-02, RF-03, RF-06)."""

    id_mujer = models.AutoField(primary_key=True)
    nombre_completo = models.CharField(max_length=150)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    curp = models.CharField(
        max_length=18,
        unique=True,
        null=True,
        blank=True,
    )
    telefono = models.CharField(max_length=14, null=True, blank=True)
    domicilio = models.CharField(max_length=250, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Mujer"
        verbose_name = "Mujer"
        verbose_name_plural = "Mujeres"

    @property
    def edad(self):
        """Edad en años cumplidos, calculada desde la fecha de nacimiento."""
        if not self.fecha_nacimiento:
            return None
        hoy = timezone.now().date()
        return hoy.year - self.fecha_nacimiento.year - (
            (hoy.month, hoy.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
        )

    def __str__(self):
        return self.nombre_completo


class Contacto(models.Model):
    """Tabla 3: Contacto (Entidad débil de Mujer - RF-02, RN-04)."""

    pk = models.CompositePrimaryKey("no_contacto", "id_mujer")
    no_contacto = models.PositiveIntegerField()
    id_mujer = models.ForeignKey(
        Mujer,
        on_delete=models.DO_NOTHING,
        db_column="id_mujer",
    )
    nombre = models.CharField(max_length=150)
    parentesco = models.CharField(max_length=50)
    telefono = models.CharField(max_length=14)
    contacto_secundario = models.CharField(max_length=150, null=True, blank=True)
    observacion_referencia = models.CharField(max_length=250, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Contacto"
        verbose_name = "Contacto adicional"
        verbose_name_plural = "Contactos adicionales"

    def __str__(self):
        return f"{self.nombre} ({self.parentesco})"


class EstudioSocioeconomico(models.Model):
    """Tabla 4: Estudio_Socioeconomico (Entidad débil de Mujer - RF-02, RF-07, RF-14)."""

    pk = models.CompositePrimaryKey("no_estudio", "id_mujer")
    no_estudio = models.PositiveIntegerField()
    id_mujer = models.ForeignKey(
        Mujer,
        on_delete=models.DO_NOTHING,
        db_column="id_mujer",
    )
    id_usuario = models.ForeignKey(
        Usuario,
        on_delete=models.DO_NOTHING,
        db_column="id_usuario",
    )
    situacion_laboral = models.CharField(max_length=100)
    tipo_actividad_economica = models.CharField(max_length=150, null=True, blank=True)
    dependencia_economica = models.CharField(max_length=150, null=True, blank=True)
    fuente_ingresos = models.CharField(max_length=150, null=True, blank=True)
    cantidad_ingresos = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    dependientes = models.CharField(max_length=200, null=True, blank=True)
    gastos_responsabilidades = models.CharField(max_length=300, null=True, blank=True)
    circunstancias_familiares_sociales = models.TextField(null=True, blank=True)
    necesidades_identificadas = models.TextField()
    condiciones_vivienda = models.CharField(max_length=250, null=True, blank=True)
    situacion_economica = models.CharField(max_length=150)

    class Meta:
        managed = False
        db_table = "Estudio_Socioeconomico"
        verbose_name = "Estudio socioeconómico"
        verbose_name_plural = "Estudios socioeconómicos"

    def __str__(self):
        return f"Estudio {self.no_estudio} - Mujer {self.id_mujer_id}"


class Expediente(models.Model):
    """Tabla 5: Expediente (Entidad fuerte - RF-01, RF-05, RF-08, RF-13)."""

    id_expediente = models.AutoField(primary_key=True)
    id_mujer = models.ForeignKey(
        Mujer,
        on_delete=models.DO_NOTHING,
        db_column="id_mujer",
    )
    id_usuario_recepcion = models.ForeignKey(
        Usuario,
        on_delete=models.DO_NOTHING,
        db_column="id_usuario_recepcion",
    )
    motivo_ayuda = models.TextField()
    riesgo_inicial = models.CharField(
        max_length=30,
        choices=[
            ("Bajo", "Bajo"),
            ("Medio", "Medio"),
            ("Alto", "Alto"),
            ("No valorado / Por determinar", "No valorado / Por determinar"),
        ],
    )
    fecha_primera_atencion = models.DateField(default=timezone.now)
    motivos_riesgo_inicial = models.TextField(null=True, blank=True)
    descripcion_sucesos = models.TextField(null=True, blank=True)
    estado_caso = models.CharField(
        max_length=20,
        choices=[
            ("Activo", "Activo"),
            ("En seguimiento", "En seguimiento"),
            ("Canalizado", "Canalizado"),
            ("Inactivo", "Inactivo"),
            ("Cerrado", "Cerrado"),
        ],
        default="Activo",
    )
    inicio_agresion = models.CharField(max_length=150, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Expediente"
        verbose_name = "Expediente"
        verbose_name_plural = "Expedientes"

    def __str__(self):
        return f"Expediente {self.id_expediente} - {self.id_mujer}"


class CierreExpediente(models.Model):
    """Tabla 13: Cierre_Expediente (Entidad débil de Expediente - RF-05, RF-13)."""

    pk = models.CompositePrimaryKey("no_cierre", "id_expediente")
    no_cierre = models.PositiveIntegerField()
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
    fecha_cierre = models.DateField(default=timezone.now)
    motivo_cierre = models.CharField(
        max_length=30,
        choices=[
            ("Conclusión del seguimiento", "Conclusión del seguimiento"),
            ("Solicitud de la mujer", "Solicitud de la mujer"),
            ("Otra circunstancia", "Otra circunstancia"),
        ],
    )
    info_adicional_cierre = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Cierre_Expediente"
        verbose_name = "Cierre de expediente"
        verbose_name_plural = "Cierres de expediente"

    def __str__(self):
        return f"Cierre {self.no_cierre} - Expediente {self.id_expediente_id}"


class ViolenciaExpediente(models.Model):
    """Tabla Violencia_Expediente (Atributo multivaluado en 1FN - RF-01, RF-13, RN-44)"""

    pk = models.CompositePrimaryKey("clave_violencia", "id_expediente")
    clave_violencia = models.PositiveIntegerField()
    id_expediente = models.ForeignKey(
        Expediente,
        on_delete=models.DO_NOTHING,
        db_column="id_expediente",
    )
    tipo_violencia = models.CharField(
        max_length=32,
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
        unique_together = (("id_expediente", "tipo_violencia"),)
        verbose_name = "Violencia del Expediente"
        verbose_name_plural = "Violencias del Expediente"

    def __str__(self):
        return f"{self.clave_violencia}: Violencia {self.tipo_violencia} - Expediente: {self.id_expediente}"

class Agresor(models.Model):
    """Tabla Agresor (Entidad débil de Expediente - RF-02, RF-13, RN-04, RN-28)"""

    pk = models.CompositePrimaryKey("no_agresor", "id_expediente")
    no_agresor = models.PositiveIntegerField()
    id_expediente = models.ForeignKey(
        Expediente,
        on_delete=models.DO_NOTHING,
        db_column="id_expediente",
    )
    nombre_identificador = models.CharField(max_length=150)
    relacion = models.CharField(
        max_length=13,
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
    edad_aproximada = models.PositiveSmallIntegerField(null=True, blank=True)
    domicilio = models.CharField(max_length=250, null=True, blank=True)
    telefono_contacto = models.CharField(max_length=100, null=True, blank=True)
    denuncias_previas = models.TextField(null=True, blank=True)
    antecedentes_amenazas = models.TextField(null=True, blank=True)
    situacion_relevante = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "Agresor"
        verbose_name = "Agresor"
        verbose_name_plural = "Agresores"

    def __str___(self):
        return f"Agresor {self.no_agresor}: {self.nombre_identificador} ({self.relacion}) - Expediente: {self.id_expediente}"

