"""
Modelos de dominio persistidos en SQLite (db.sqlite3):
- PaqueteServicio: Catálogo oficial de paquetes de lavado.
- OrdenLavado: Registro de orden de servicio con folio único (LAV-XXXXXX),
  variables de entrada del vehículo y trazabilidad completa de la recomendación.
"""
from django.db import models


class PaqueteServicio(models.Model):
    """Representa un paquete del catálogo de servicios del autolavado."""

    codigo = models.CharField(max_length=50, unique=True, db_index=True)
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField()
    precio = models.DecimalField(max_digits=8, decimal_places=2)
    duracion_minutos = models.PositiveIntegerField()
    incluye_interior = models.BooleanField(default=False)
    incluye_encerado = models.BooleanField(default=False)

    class Meta:
        ordering = ['precio']
        verbose_name = 'Paquete de Servicio'
        verbose_name_plural = 'Paquetes de Servicio'

    def __str__(self) -> str:
        return f"{self.nombre} ({self.codigo}) - ${self.precio} MXN"

    def to_dict(self) -> dict:
        """Serializa la entidad al contrato JSON esperado por la API y Flutter."""
        return {
            'id': self.id,
            'codigo': self.codigo,
            'nombre': self.nombre,
            'descripcion': self.descripcion,
            'precio': float(self.precio),
            'duracion_minutos': int(self.duracion_minutos),
            'incluye_interior': bool(self.incluye_interior),
            'incluye_encerado': bool(self.incluye_encerado),
        }


class OrdenLavado(models.Model):
    """
    Representa una orden de servicio generada tras evaluar el vehículo del cliente
    con el modelo de Machine Learning (.joblib) y las reglas de negocio (Strategy).
    """

    TAMANO_CHOICES = [
        (1, 'Compacto'),
        (2, 'Sedán'),
        (3, 'SUV'),
        (4, 'Pickup / Van'),
    ]

    folio = models.CharField(max_length=20, unique=True, db_index=True)
    nombre_cliente = models.CharField(max_length=150)
    placas = models.CharField(max_length=30)

    # 5 variables de entrada (features)
    tamano_vehiculo = models.PositiveSmallIntegerField(choices=TAMANO_CHOICES)
    nivel_suciedad = models.PositiveSmallIntegerField()
    dias_sin_lavar = models.PositiveIntegerField()
    tiene_pelo_mascota = models.BooleanField(default=False)
    tiempo_disponible_min = models.PositiveIntegerField()

    # Salida del recomendador (ML + Reglas Strategy)
    paquete_predicho_modelo = models.CharField(max_length=50)
    paquete_final_recomendado = models.CharField(max_length=50)
    confianza = models.FloatField()
    corregido_por_reglas = models.BooleanField(default=False)
    explicacion_regla = models.TextField(blank=True, default='')
    ranking_alternativas = models.JSONField(default=list)

    # Relación con el catálogo oficial
    paquete_servicio = models.ForeignKey(
        PaqueteServicio,
        on_delete=models.PROTECT,
        related_name='ordenes',
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']
        verbose_name = 'Orden de Lavado'
        verbose_name_plural = 'Órdenes de Lavado'

    def __str__(self) -> str:
        return f"{self.folio} - {self.nombre_cliente} ({self.paquete_final_recomendado})"

    def to_contract_dict(self) -> dict:
        """
        Construye exactamente el contrato JSON especificado para:
        POST /api/recomendar/ y GET /api/ordenes/<folio>/
        """
        creado_iso = (
            self.creado_en.strftime('%Y-%m-%dT%H:%M:%SZ')
            if self.creado_en
            else None
        )
        return {
            'folio': self.folio,
            'nombre_cliente': self.nombre_cliente,
            'placas': self.placas,
            'entradas': {
                'tamano_vehiculo': int(self.tamano_vehiculo),
                'nivel_suciedad': int(self.nivel_suciedad),
                'dias_sin_lavar': int(self.dias_sin_lavar),
                'tiene_pelo_mascota': bool(self.tiene_pelo_mascota),
                'tiempo_disponible_min': int(self.tiempo_disponible_min),
            },
            'recomendacion': {
                'clase_recomendada': self.paquete_final_recomendado,
                'prediccion_original_modelo': self.paquete_predicho_modelo,
                'confianza': round(float(self.confianza), 4),
                'corregido_por_reglas': bool(self.corregido_por_reglas),
                'explicacion_regla': self.explicacion_regla,
                'ranking_alternativas': self.ranking_alternativas,
            },
            'paquete_detalle': self.paquete_servicio.to_dict(),
            'creado_en': creado_iso,
        }

