"""
Middleware ligero de CORS (Patrón Intercepting Filter).
Permite que la aplicación Flutter (Android, iOS, Web o Desktop) consuma la API REST
sin conflictos de paquetes de terceros.
"""
from django.http import HttpResponse


class OpenCorsMiddleware:
    """
    Filtro HTTP transversal que inyecta cabeceras CORS abiertas y responde
    solicitudes preflight (OPTIONS) para clientes multiplataforma.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == 'OPTIONS':
            response = HttpResponse(status=200)
        else:
            response = self.get_response(request)

        response['Access-Control-Allow-Origin'] = '*'
        response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
        response['Access-Control-Allow-Headers'] = (
            'Origin, Content-Type, Accept, Authorization, X-Requested-With'
        )
        response['Access-Control-Max-Age'] = '86400'
        return response

