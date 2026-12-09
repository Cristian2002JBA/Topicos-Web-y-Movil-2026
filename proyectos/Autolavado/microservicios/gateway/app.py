"""
API Gateway local (Puerto 8000).
Punto de entrada único para Flutter y clientes HTTP.
Centraliza CORS, enrutamiento, verificación de salud (/health/) y degradación
controlada cuando algún microservicio cae.

Rutas:
- GET  /                              -> Resumen de arquitectura y rutas
- GET  /health/ (y /health, /salud)   -> Estado vivo de los 3 microservicios
- GET  /salud/catalogo|recomendar|asistente
- GET  /api/catalogo/*                -> ms-catalogo-ordenes (:8001)
- GET  /api/ordenes/*                 -> ms-catalogo-ordenes (:8001)
- POST /api/recomendar/               -> ms-catalogo-ordenes (:8001) (orquesta ms-recomendador + Plan B)
- POST /api/asistente/                -> ms-asistente (:8003) (con fallback JSON si cae)
- POST /api/sugerir/                  -> ms-recomendador (:8002) directo
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import sys

import requests


HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', '8000'))
CATALOGO_SERVICE_URL = os.getenv('CATALOGO_SERVICE_URL', 'http://127.0.0.1:8001').strip().rstrip('/')
RECOMENDAR_SERVICE_URL = os.getenv('RECOMENDAR_SERVICE_URL', 'http://127.0.0.1:8002').strip().rstrip('/')
ASISTENTE_SERVICE_URL = os.getenv('ASISTENTE_SERVICE_URL', 'http://127.0.0.1:8003').strip().rstrip('/')


_HTTP_SESSION = requests.Session()
_HTTP_SESSION.trust_env = False


def _asistente_fallback_payload(motivo: str) -> dict:
    """
    Respuesta degradada compatible con el modelo RespuestaAsistente de Flutter
    cuando ms-asistente está caído o no responde.
    """
    return {
        'intencion': 'servicio_no_disponible',
        'confianza': 0.0,
        'respuesta': (
            'El microservicio del Asistente (ms-asistente) está temporalmente fuera de servicio. '
            'Puedes seguir usando normalmente el Catálogo, el Recomendador y la Consulta de Folio.'
        ),
        'folio_consultado': None,
        'accion_sugerida': 'catalogo',
        'datos_relacionados': {
            'plan_b': True,
            'servicio': 'ms-asistente',
            'disponible': False,
            'detalle': motivo,
        },
    }


def _verificar_servicio(nombre: str, base_url: str, timeout: float = 1.5) -> tuple[bool, dict]:
    try:
        resp = _HTTP_SESSION.get(f'{base_url}/health', timeout=timeout)
        if resp.status_code == 200:
            detalle = resp.json()
            return True, {'estado': 'up', 'url': base_url, 'detalle': detalle}
        return False, {'estado': 'down', 'url': base_url, 'error': f'HTTP {resp.status_code}'}
    except (requests.RequestException, ValueError) as exc:
        return False, {'estado': 'down', 'url': base_url, 'error': str(exc)}


class GatewayHandler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, format: str, *args) -> None:
        sys.stdout.write(f"[api-gateway] {self.address_string()} - {format % args}\n")
        sys.stdout.flush()

    def _send_cors_headers(self) -> None:
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Accept, Authorization')

    def _send_bytes(self, status: int, content_type: str, payload: bytes) -> None:
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(payload)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(payload)

    def _send_json(self, status: int, data: dict | list) -> None:
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self._send_bytes(status, 'application/json; charset=utf-8', body)

    def _proxy_request(
        self,
        method: str,
        target_url: str,
        timeout: float,
        nombre_servicio: str,
        body: bytes | None = None,
        fallback_asistente: bool = False,
    ) -> None:
        headers = {'Accept': 'application/json'}
        if body is not None:
            headers['Content-Type'] = self.headers.get('Content-Type', 'application/json; charset=utf-8')

        try:
            resp = _HTTP_SESSION.request(
                method=method,
                url=target_url,
                data=body,
                headers=headers,
                timeout=timeout,
            )
            content_type = resp.headers.get('Content-Type', 'application/json; charset=utf-8')
            self._send_bytes(resp.status_code, content_type, resp.content)
        except requests.RequestException as exc:
            if fallback_asistente:
                self._send_json(200, _asistente_fallback_payload(str(exc)))
                return
            self._send_json(
                503,
                {
                    'error': f'El microservicio {nombre_servicio} no está disponible en este momento.',
                    'servicio': nombre_servicio,
                    'disponible': False,
                    'detalle': str(exc),
                },
            )

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors_headers()
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self) -> None:
        ruta_completa = self.path
        ruta = ruta_completa.split('?', 1)[0].rstrip('/') or '/'

        if ruta == '/':
            self._send_json(
                200,
                {
                    'sistema': 'Autolavado Inteligente — API Gateway (Microservicios)',
                    'estado': 'activo',
                    'gateway': f'http://127.0.0.1:{PORT}',
                    'servicios': {
                        'ms_catalogo_ordenes': CATALOGO_SERVICE_URL,
                        'ms_recomendador': RECOMENDAR_SERVICE_URL,
                        'ms_asistente': ASISTENTE_SERVICE_URL,
                    },
                    'endpoints': {
                        'health': '/health/',
                        'catalogo': '/api/catalogo/?q=',
                        'detalle_paquete': '/api/catalogo/<id>/',
                        'recomendar_y_crear_orden': 'POST /api/recomendar/',
                        'consultar_orden_por_folio': '/api/ordenes/<folio>/',
                        'listar_ordenes': '/api/ordenes/',
                        'asistente': 'POST /api/asistente/',
                        'sugerir_directo': 'POST /api/sugerir/',
                    },
                },
            )
            return

        if ruta in ('/health', '/salud', '/api/health'):
            ok_cat, info_cat = _verificar_servicio('ms-catalogo-ordenes', CATALOGO_SERVICE_URL)
            ok_rec, info_rec = _verificar_servicio('ms-recomendador', RECOMENDAR_SERVICE_URL)
            ok_asi, info_asi = _verificar_servicio('ms-asistente', ASISTENTE_SERVICE_URL)
            estado_global = 'ok' if (ok_cat and ok_rec and ok_asi) else 'degraded'
            self._send_json(
                200,
                {
                    'servicio': 'api-gateway',
                    'estado': estado_global,
                    'servicios': {
                        'ms_catalogo_ordenes': info_cat,
                        'ms_recomendador': info_rec,
                        'ms_asistente': info_asi,
                    },
                },
            )
            return

        if ruta == '/salud/catalogo':
            ok, info = _verificar_servicio('ms-catalogo-ordenes', CATALOGO_SERVICE_URL)
            self._send_json(200 if ok else 503, info)
            return
        if ruta == '/salud/recomendar':
            ok, info = _verificar_servicio('ms-recomendador', RECOMENDAR_SERVICE_URL)
            self._send_json(200 if ok else 503, info)
            return
        if ruta == '/salud/asistente':
            ok, info = _verificar_servicio('ms-asistente', ASISTENTE_SERVICE_URL)
            self._send_json(200 if ok else 503, info)
            return

        if ruta.startswith('/api/catalogo') or ruta.startswith('/api/ordenes'):
            self._proxy_request(
                method='GET',
                target_url=f'{CATALOGO_SERVICE_URL}{ruta_completa}',
                timeout=8.0,
                nombre_servicio='ms-catalogo-ordenes',
            )
            return

        self._send_json(404, {'error': f'Ruta no encontrada en api-gateway: {ruta}'})

    def do_POST(self) -> None:
        ruta_completa = self.path
        ruta = ruta_completa.split('?', 1)[0].rstrip('/') or '/'
        content_length = int(self.headers.get('Content-Length', '0') or 0)
        body = self.rfile.read(content_length) if content_length > 0 else b''

        if ruta.startswith('/api/recomendar'):
            self._proxy_request(
                method='POST',
                target_url=f'{CATALOGO_SERVICE_URL}{ruta_completa}',
                timeout=10.0,
                nombre_servicio='ms-catalogo-ordenes',
                body=body,
            )
            return

        if ruta.startswith('/api/asistente'):
            self._proxy_request(
                method='POST',
                target_url=f'{ASISTENTE_SERVICE_URL}/asistente',
                timeout=5.0,
                nombre_servicio='ms-asistente',
                body=body,
                fallback_asistente=True,
            )
            return

        if ruta.startswith('/api/sugerir'):
            self._proxy_request(
                method='POST',
                target_url=f'{RECOMENDAR_SERVICE_URL}/sugerir',
                timeout=5.0,
                nombre_servicio='ms-recomendador',
                body=body,
            )
            return

        self._send_json(404, {'error': f'Ruta POST no encontrada en api-gateway: {ruta}'})


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), GatewayHandler)
    print(
        f'[api-gateway] Escuchando en http://{HOST}:{PORT} -> '
        f'catalogo={CATALOGO_SERVICE_URL}, recomendar={RECOMENDAR_SERVICE_URL}, asistente={ASISTENTE_SERVICE_URL}'
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
