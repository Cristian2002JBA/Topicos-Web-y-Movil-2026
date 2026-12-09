"""
Enrutador raíz (Patrón Front Controller).
Centraliza todas las peticiones HTTP entrantes y las delega al módulo de lavados.
"""
import os
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def root_status_view(request):
    """Vista informativa en la raíz del servidor para verificar disponibilidad."""
    recomendar_url = os.getenv('RECOMENDAR_SERVICE_URL', '').strip() or None
    return JsonResponse({
        'sistema': 'Autolavado Inteligente — Proyecto 1 (Monolito Django + ML + Reglas Strategy)',
        'estado': 'activo',
        'modo': 'microservicio' if recomendar_url else 'monolito',
        'endpoints': {
            'health': '/health/',
            'catalogo': '/api/catalogo/?q=',
            'detalle_paquete': '/api/catalogo/<id>/',
            'recomendar_y_crear_orden': 'POST /api/recomendar/',
            'consultar_orden_por_folio': '/api/ordenes/<folio>/',
            'listar_ordenes': '/api/ordenes/',
            'asistente': 'POST /api/asistente/',
        },
    })


def health_view(request):
    """Endpoint de salud para monitoreo en arquitectura de microservicios."""
    recomendar_url = os.getenv('RECOMENDAR_SERVICE_URL', '').strip() or None
    return JsonResponse({
        'servicio': 'ms-catalogo-ordenes',
        'estado': 'ok',
        'modo': 'microservicio' if recomendar_url else 'monolito',
        'recomendar_service_url': recomendar_url,
    })


urlpatterns = [
    path('', root_status_view, name='root-status'),
    path('health/', health_view, name='health'),
    path('salud/', health_view, name='salud'),
    path('api/health/', health_view, name='api-health'),
    path('admin/', admin.site.urls),
    path('api/', include('lavados.urls')),
]

