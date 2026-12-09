"""
Microservicio ms-asistente (Puerto 8003).
Hostea el clasificador de intenciones TF-IDF + LogisticRegression (.joblib)
y el Patrón Adapter (AsistenteHttpAdapter), consultando datos vivos del catálogo
y folios por HTTP hacia ms-catalogo-ordenes (CATALOGO_SERVICE_URL).

Endpoints:
- GET  /health (y /health/, /salud)
- POST /asistente (y /asistente/, /api/asistente, /api/asistente/)
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys

import joblib
import requests


def _resolver_rutas() -> tuple[Path, Path]:
    """
    Resuelve la ruta de train_assistant y modelo_asistente.joblib tanto
    en el repositorio local como dentro de Docker (/app).
    """
    actual = Path(__file__).resolve().parent
    raiz_autolavado = actual.parent.parent
    backend_dir = raiz_autolavado / 'autolavado_backend'

    if (backend_dir / 'ml' / 'train_assistant.py').exists():
        if str(backend_dir) not in sys.path:
            sys.path.insert(0, str(backend_dir))
        modelo_default = backend_dir / 'ml' / 'modelo_asistente.joblib'
        return backend_dir, modelo_default

    if str(actual) not in sys.path:
        sys.path.insert(0, str(actual))
    modelo_default = actual / 'ml' / 'modelo_asistente.joblib'
    return actual, modelo_default


_BASE_MODULOS, _DEFAULT_MODEL_PATH = _resolver_rutas()

from ml.train_assistant import extraer_folio, normalizar_texto


HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', '8003'))
MODEL_PATH = Path(os.getenv('MODEL_PATH', str(_DEFAULT_MODEL_PATH)))
CATALOGO_SERVICE_URL = os.getenv('CATALOGO_SERVICE_URL', 'http://127.0.0.1:8001').strip().rstrip('/')
CATALOGO_TIMEOUT = float(os.getenv('CATALOGO_TIMEOUT', '3.0'))
UMBRAL_CONFIANZA_MINIMA = 0.35

_ARTEFACTO_CACHE: dict | None = None


def obtener_artefacto() -> dict:
    """Carga singleton/caché en RAM de modelo_asistente.joblib."""
    global _ARTEFACTO_CACHE
    if _ARTEFACTO_CACHE is None:
        if not MODEL_PATH.exists():
            from ml.train_assistant import entrenar_y_guardar_asistente

            _ARTEFACTO_CACHE = entrenar_y_guardar_asistente(MODEL_PATH)
        else:
            _ARTEFACTO_CACHE = joblib.load(MODEL_PATH)
    return _ARTEFACTO_CACHE


class AsistenteHttpAdapter:
    """
    Patrón Adapter (GoF) desacoplado por HTTP:
    Traduce la predicción cruda del modelo NLP y los datos vivos consultados por
    HTTP a ms-catalogo-ordenes al contrato JSON uniforme esperado por Flutter.
    """

    def __init__(self, catalogo_url: str, timeout: float = 3.0):
        self.catalogo_url = catalogo_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
        self.session.trust_env = False

    def _consultar_catalogo(self) -> tuple[list[dict] | None, str | None]:
        try:
            resp = self.session.get(
                f'{self.catalogo_url}/api/catalogo/',
                timeout=self.timeout,
            )
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    return data, None
            return None, f'HTTP {resp.status_code}'
        except (requests.RequestException, ValueError) as exc:
            return None, str(exc)

    def _consultar_folio(self, folio: str) -> tuple[dict | None, bool, str | None]:
        """
        Retorna (contrato_orden, servicio_disponible, detalle_error).
        - Si HTTP 200: (dict, True, None)
        - Si HTTP 404: (None, True, None)
        - Si falla conexión/timeout: (None, False, error)
        """
        try:
            resp = self.session.get(
                f'{self.catalogo_url}/api/ordenes/{folio}/',
                timeout=self.timeout,
            )
            if resp.status_code == 200:
                return resp.json(), True, None
            if resp.status_code == 404:
                return None, True, None
            return None, False, f'HTTP {resp.status_code}'
        except (requests.RequestException, ValueError) as exc:
            return None, False, str(exc)

    def adaptar(
        self,
        intencion: str,
        confianza: float,
        folio_detectado: str | None,
    ) -> dict:
        confianza_redondeada = round(float(confianza), 4)

        intencion_efectiva = intencion
        if folio_detectado and intencion_efectiva not in ('consulta_folio', 'explicar_recomendacion'):
            intencion_efectiva = 'consulta_folio'

        if confianza_redondeada < UMBRAL_CONFIANZA_MINIMA and not folio_detectado:
            intencion_efectiva = 'fuera_de_dominio'

        if intencion_efectiva == 'consulta_folio':
            return self._construir_respuesta_folio(confianza_redondeada, folio_detectado)
        if intencion_efectiva == 'consulta_catalogo':
            return self._construir_respuesta_catalogo(confianza_redondeada)
        if intencion_efectiva == 'explicar_recomendacion':
            return self._construir_respuesta_explicacion(confianza_redondeada, folio_detectado)
        if intencion_efectiva == 'solicitar_recomendacion':
            return self._construir_respuesta_solicitar_recomendacion(confianza_redondeada)
        if intencion_efectiva == 'saludo_ayuda':
            return self._construir_respuesta_saludo(confianza_redondeada)
        return self._construir_respuesta_fuera_de_dominio(confianza_redondeada)

    def _construir_respuesta_saludo(self, confianza: float) -> dict:
        return {
            'intencion': 'saludo_ayuda',
            'confianza': confianza,
            'respuesta': (
                'Hola, soy el Asistente Inteligente del Autolavado. Puedo ayudarte a: '
                '(1) consultar precios, duración y cobertura de nuestros paquetes del catálogo, '
                '(2) revisar el estado de una orden usando tu folio (ej. LAV-8F3A12), '
                '(3) explicar cómo funcionan el modelo y las reglas de recomendación, o '
                '(4) enviarte al recomendador oficial para evaluar tu vehículo.'
            ),
            'folio_consultado': None,
            'accion_sugerida': None,
            'datos_relacionados': {},
        }

    def _construir_respuesta_folio(
        self,
        confianza: float,
        folio_detectado: str | None,
    ) -> dict:
        if not folio_detectado:
            return {
                'intencion': 'consulta_folio',
                'confianza': confianza,
                'respuesta': (
                    'Para consultar tu orden necesito el número de folio en formato '
                    'LAV-XXXXXX (por ejemplo, LAV-8F3A12). También puedes abrir la '
                    'pestaña "Consultar Folio" para buscarlo directamente.'
                ),
                'folio_consultado': None,
                'accion_sugerida': 'consulta_folio',
                'datos_relacionados': {},
            }

        contrato, disponible, error = self._consultar_folio(folio_detectado)
        if not disponible:
            return {
                'intencion': 'consulta_folio',
                'confianza': confianza,
                'respuesta': (
                    f'No pude consultar el folio {folio_detectado} porque el microservicio '
                    'de catálogo y órdenes (ms-catalogo-ordenes) no respondió en este momento. '
                    'Intenta de nuevo más tarde.'
                ),
                'folio_consultado': folio_detectado,
                'accion_sugerida': 'consulta_folio',
                'datos_relacionados': {
                    'servicio_catalogo_disponible': False,
                    'detalle': error,
                },
            }

        if not contrato:
            return {
                'intencion': 'consulta_folio',
                'confianza': confianza,
                'respuesta': (
                    f'No encontré ninguna orden registrada con el folio {folio_detectado} '
                    'en la base de datos. Verifica que los 6 caracteres después de "LAV-" '
                    'sean correctos o consulta en la pestaña "Consultar Folio".'
                ),
                'folio_consultado': folio_detectado,
                'accion_sugerida': 'consulta_folio',
                'datos_relacionados': {'encontrado': False},
            }

        paquete = contrato['paquete_detalle']
        rec = contrato['recomendacion']

        if rec.get('corregido_por_reglas'):
            detalle_regla = (
                f" El modelo predijo '{rec['prediccion_original_modelo']}', pero las reglas "
                f"operativas lo ajustaron a '{rec['clase_recomendada']}'. "
                f"Motivo: {rec['explicacion_regla']}"
            )
        else:
            detalle_regla = (
                f" Fue asignado directamente por el modelo con "
                f"{rec['confianza'] * 100:.1f}% de confianza sin corrección por reglas."
            )

        respuesta = (
            f"Orden {contrato['folio']} a nombre de {contrato['nombre_cliente']} "
            f"(placas {contrato['placas']}): tiene asignado el paquete '{paquete['nombre']}' "
            f"(${paquete['precio']:.2f} MXN, {paquete['duracion_minutos']} min).{detalle_regla}"
        )

        return {
            'intencion': 'consulta_folio',
            'confianza': confianza,
            'respuesta': respuesta,
            'folio_consultado': contrato['folio'],
            'accion_sugerida': 'consulta_folio',
            'datos_relacionados': contrato,
        }

    def _construir_respuesta_catalogo(self, confianza: float) -> dict:
        paquetes_dict, error = self._consultar_catalogo()
        if paquetes_dict is None:
            return {
                'intencion': 'consulta_catalogo',
                'confianza': confianza,
                'respuesta': (
                    'El microservicio de catálogo y órdenes (ms-catalogo-ordenes) no está '
                    'disponible temporalmente, por lo que no puedo listar precios en vivo en este momento.'
                ),
                'folio_consultado': None,
                'accion_sugerida': 'catalogo',
                'datos_relacionados': {
                    'servicio_catalogo_disponible': False,
                    'detalle': error,
                },
            }

        lineas = []
        for p in paquetes_dict:
            extras = ['incluye interior' if p.get('incluye_interior') else 'solo exterior']
            if p.get('incluye_encerado'):
                extras.append('encerado y chasis')
            lineas.append(
                f"- {p['nombre']} ({p['codigo']}): ${float(p['precio']):.2f} MXN, "
                f"{p['duracion_minutos']} min ({', '.join(extras)})"
            )

        respuesta = (
            'Estos son los paquetes vigentes en nuestro catálogo:\n'
            + '\n'.join(lineas)
            + '\nSi deseas saber cuál te conviene según la suciedad de tu vehículo y tu tiempo, '
            'puedes ir al Recomendador.'
        )

        return {
            'intencion': 'consulta_catalogo',
            'confianza': confianza,
            'respuesta': respuesta,
            'folio_consultado': None,
            'accion_sugerida': 'catalogo',
            'datos_relacionados': {'paquetes': paquetes_dict},
        }

    def _construir_respuesta_explicacion(
        self,
        confianza: float,
        folio_detectado: str | None,
    ) -> dict:
        if folio_detectado:
            contrato, disponible, error = self._consultar_folio(folio_detectado)
            if not disponible:
                return {
                    'intencion': 'explicar_recomendacion',
                    'confianza': confianza,
                    'respuesta': (
                        f'No pude consultar el folio {folio_detectado} porque ms-catalogo-ordenes '
                        'no respondió. El recomendador combina RandomForest + 3 reglas Strategy '
                        '(tiempo < 30 min -> express, pelo mascota >= 60 min -> detallado_interior, '
                        'SUV/Pickup lodo 5 >= 100 min -> premium_completo).'
                    ),
                    'folio_consultado': folio_detectado,
                    'accion_sugerida': 'consulta_folio',
                    'datos_relacionados': {
                        'servicio_catalogo_disponible': False,
                        'detalle': error,
                    },
                }

            if contrato:
                rec = contrato['recomendacion']
                if rec.get('corregido_por_reglas'):
                    respuesta = (
                        f"En la orden {contrato['folio']}, el modelo RandomForest predijo originalmente "
                        f"'{rec['prediccion_original_modelo']}' ({rec['confianza'] * 100:.1f}% de confianza), "
                        f"pero la recomendación final cambió a '{rec['clase_recomendada']}'. "
                        f"Explicación exacta registrada: {rec['explicacion_regla']}"
                    )
                else:
                    respuesta = (
                        f"En la orden {contrato['folio']}, el modelo RandomForest predijo "
                        f"'{rec['clase_recomendada']}' con {rec['confianza'] * 100:.1f}% de confianza "
                        f"y no se activó ninguna corrección por reglas: {rec['explicacion_regla']}"
                    )
                return {
                    'intencion': 'explicar_recomendacion',
                    'confianza': confianza,
                    'respuesta': respuesta,
                    'folio_consultado': contrato['folio'],
                    'accion_sugerida': 'consulta_folio',
                    'datos_relacionados': contrato,
                }

            return {
                'intencion': 'explicar_recomendacion',
                'confianza': confianza,
                'respuesta': (
                    f'No encontré el folio {folio_detectado} para mostrarte su regla exacta, '
                    'pero nuestro sistema funciona en dos pasos: primero el modelo RandomForest '
                    'evalúa tamaño, suciedad, días sin lavar, pelo de mascota y tiempo; después '
                    'se evalúan 3 reglas operativas (tiempo < 30 min -> express, pelo de mascota '
                    'con >= 60 min -> detallado_interior, y SUV/Pickup con lodo 5 y >= 100 min -> '
                    'premium_completo).'
                ),
                'folio_consultado': folio_detectado,
                'accion_sugerida': 'consulta_folio',
                'datos_relacionados': {'encontrado': False},
            }

        return {
            'intencion': 'explicar_recomendacion',
            'confianza': confianza,
            'respuesta': (
                'El recomendador combina un modelo RandomForestClassifier (que analiza el estado '
                'físico del vehículo y calcula el porcentaje de confianza) con 3 reglas de negocio '
                'pos-predicción: (1) si tienes menos de 30 min, ajusta a express; (2) si hay pelo de '
                'mascota y >= 60 min, escala a detallado_interior; y (3) si es SUV/Pickup con lodo '
                'nivel 5 y >= 100 min, escala a premium_completo. Cuando eso ocurre verás '
                '"corregido_por_reglas" activo junto con la predicción original y la explicación.'
            ),
            'folio_consultado': None,
            'accion_sugerida': 'recomendar',
            'datos_relacionados': {},
        }

    def _construir_respuesta_solicitar_recomendacion(self, confianza: float) -> dict:
        return {
            'intencion': 'solicitar_recomendacion',
            'confianza': confianza,
            'respuesta': (
                'Para no adivinar ni darte un paquete incorrecto, las recomendaciones oficiales se '
                'calculan únicamente en el Recomendador del sistema (endpoint POST /api/recomendar/), '
                'donde evaluamos el tamaño de tu vehículo, nivel de suciedad, días sin lavar, pelo '
                'de mascota y tiempo disponible para generar tu folio único. Usa el botón de abajo '
                'para ir directo al formulario de Recomendación.'
            ),
            'folio_consultado': None,
            'accion_sugerida': 'recomendar',
            'datos_relacionados': {'endpoint': '/api/recomendar/'},
        }

    def _construir_respuesta_fuera_de_dominio(self, confianza: float) -> dict:
        return {
            'intencion': 'fuera_de_dominio',
            'confianza': confianza,
            'respuesta': (
                'Solo puedo ayudarte con temas relacionados al Autolavado: consultar paquetes y '
                'precios del catálogo, revisar órdenes por folio (LAV-XXXXXX), explicar resultados '
                'de recomendación o dirigirte al formulario para evaluar tu vehículo.'
            ),
            'folio_consultado': None,
            'accion_sugerida': None,
            'datos_relacionados': {},
        }


def responder_mensaje(mensaje: str) -> dict:
    folio_detectado = extraer_folio(mensaje)
    texto_normalizado = normalizar_texto(mensaje)

    artefacto = obtener_artefacto()
    pipeline = artefacto['pipeline']
    clases = [str(c) for c in pipeline.classes_]

    probabilidades = pipeline.predict_proba([texto_normalizado])[0]
    indice_max = int(probabilidades.argmax())
    intencion_predicha = clases[indice_max]
    confianza = float(probabilidades[indice_max])

    adapter = AsistenteHttpAdapter(CATALOGO_SERVICE_URL, timeout=CATALOGO_TIMEOUT)
    return adapter.adaptar(
        intencion=intencion_predicha,
        confianza=confianza,
        folio_detectado=folio_detectado,
    )


class AsistenteHandler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, format: str, *args) -> None:
        sys.stdout.write(f"[ms-asistente] {self.address_string()} - {format % args}\n")
        sys.stdout.flush()

    def _send_json(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Accept, Authorization')
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Accept, Authorization')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self) -> None:
        ruta = self.path.split('?', 1)[0].rstrip('/') or '/'
        if ruta in ('/', '/health', '/salud'):
            artefacto = obtener_artefacto()
            self._send_json(
                200,
                {
                    'servicio': 'ms-asistente',
                    'estado': 'ok',
                    'modelo': MODEL_PATH.name,
                    'version': artefacto.get('version', '1.0.0'),
                    'catalogo_url': CATALOGO_SERVICE_URL,
                },
            )
            return
        self._send_json(404, {'error': f'Ruta no encontrada en ms-asistente: {ruta}'})

    def do_POST(self) -> None:
        ruta = self.path.split('?', 1)[0].rstrip('/') or '/'
        if ruta not in ('/asistente', '/api/asistente'):
            self._send_json(404, {'error': f'Ruta no encontrada en ms-asistente: {ruta}'})
            return

        content_length = int(self.headers.get('Content-Length', '0') or 0)
        raw_body = self.rfile.read(content_length) if content_length > 0 else b'{}'
        try:
            payload = json.loads(raw_body.decode('utf-8') or '{}')
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {'error': 'El cuerpo de la petición no contiene un JSON válido.'})
            return

        if not isinstance(payload, dict):
            self._send_json(400, {'error': 'El cuerpo JSON debe ser un objeto.'})
            return

        mensaje = str(payload.get('mensaje', '')).strip()
        if not mensaje:
            self._send_json(
                400,
                {'error': "El campo 'mensaje' es obligatorio y no puede estar vacío."},
            )
            return

        respuesta = responder_mensaje(mensaje)
        self._send_json(200, respuesta)


def main() -> None:
    obtener_artefacto()
    server = ThreadingHTTPServer((HOST, PORT), AsistenteHandler)
    print(
        f'[ms-asistente] Escuchando en http://{HOST}:{PORT} '
        f'(modelo: {MODEL_PATH}, catalogo: {CATALOGO_SERVICE_URL})'
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
