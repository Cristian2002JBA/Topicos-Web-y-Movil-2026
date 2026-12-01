"""
Enrutador raíz (Patrón Front Controller).
Centraliza todas las peticiones HTTP entrantes y las delega al módulo de lavados.
"""
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def root_status_view(request):
    """Vista informativa en la raíz del servidor para verificar disponibilidad."""
    return JsonResponse({
        'sistema': 'Autolavado Inteligente — Proyecto 1 (Monolito Django + ML + Reglas Strategy)',
        'estado': 'activo',
        'endpoints': {
            'catalogo': '/api/catalogo/?q=',
            'detalle_paquete': '/api/catalogo/<id>/',
            'recomendar_y_crear_orden': 'POST /api/recomendar/',
            'consultar_orden_por_folio': '/api/ordenes/<folio>/',
            'listar_ordenes': '/api/ordenes/',
            'asistente': 'POST /api/asistente/',
        },
    })


urlpatterns = [
    path('', root_status_view, name='root-status'),
    path('admin/', admin.site.urls),
    path('api/', include('lavados.urls')),
]

