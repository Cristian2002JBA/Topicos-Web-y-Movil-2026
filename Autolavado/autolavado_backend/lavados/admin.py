from django.contrib import admin
from .models import OrdenLavado, PaqueteServicio


@admin.register(PaqueteServicio)
class PaqueteServicioAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'codigo',
        'nombre',
        'precio',
        'duracion_minutos',
        'incluye_interior',
        'incluye_encerado',
    )
    search_fields = ('codigo', 'nombre', 'descripcion')


@admin.register(OrdenLavado)
class OrdenLavadoAdmin(admin.ModelAdmin):
    list_display = (
        'folio',
        'nombre_cliente',
        'placas',
        'paquete_predicho_modelo',
        'paquete_final_recomendado',
        'confianza',
        'corregido_por_reglas',
        'creado_en',
    )
    list_filter = ('corregido_por_reglas', 'paquete_final_recomendado', 'tamano_vehiculo')
    search_fields = ('folio', 'nombre_cliente', 'placas')

