"""
Microservicio ms-recomendador (Puerto 8002).
Hostea exclusivamente el modelo RandomForest (.joblib) y las 3 reglas
operativas del Patrón Strategy (lavados/reglas.py), sin Django ni SQLite.

Endpoints:
- GET  /health (y /health/, /salud)
- POST /sugerir (y /sugerir/, /recomendar, /recomendar/)
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys

import joblib
import pandas as pd


def _resolver_rutas() -> tuple[Path, Path]:
    """
    Resuelve la ruta de reglas/ml tanto ejecutando desde el repositorio local
    (`proyectos/Autolavado/microservicios/ms_recomendador`) como dentro de Docker (`/app`).
    """
    actual = Path(__file__).resolve().parent
    raiz_autolavado = actual.parent.parent
    backend_dir = raiz_autolavado / 'autolavado_backend'

    if (backend_dir / 'lavados' / 'reglas.py').exists():
        if str(backend_dir) not in sys.path:
            sys.path.insert(0, str(backend_dir))
        modelo_default = backend_dir / 'ml' / 'recomendador_autolavado.joblib'
        return backend_dir, modelo_default

    if str(actual) not in sys.path:
        sys.path.insert(0, str(actual))
    modelo_default = actual / 'ml' / 'recomendador_autolavado.joblib'
    return actual, modelo_default


_BASE_MODULOS, _DEFAULT_MODEL_PATH = _resolver_rutas()

try:
    from lavados.reglas import (
        ReglaLodoPesadoPickupStrategy,
        ReglaPeloMascotaStrategy,
        ReglaTiempoLimiteStrategy,
    )
except ImportError:
    from reglas import (
        ReglaLodoPesadoPickupStrategy,
        ReglaPeloMascotaStrategy,
        ReglaTiempoLimiteStrategy,
    )


MODEL_PATH = Path(os.getenv('MODEL_PATH', str(_DEFAULT_MODEL_PATH)))
HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', '8002'))

_ARTEFACTO_CACHE: dict | None = None
_REGLAS = [
    ReglaTiempoLimiteStrategy(),
    ReglaPeloMascotaStrategy(),
    ReglaLodoPesadoPickupStrategy(),
]


def _parsear_booleano(valor) -> bool:
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)):
        return int(valor) != 0
    if isinstance(valor, str):
        return valor.strip().lower() in ('true', '1', 'si', 'sí', 'yes')
    return False


def obtener_artefacto() -> dict:
    """Carga singleton/caché en RAM del archivo .joblib."""
    global _ARTEFACTO_CACHE
    if _ARTEFACTO_CACHE is None:
        if not MODEL_PATH.exists():
            from ml.train_model import entrenar_y_guardar_modelo

            _ARTEFACTO_CACHE = entrenar_y_guardar_modelo(MODEL_PATH)
        else:
            _ARTEFACTO_CACHE = joblib.load(MODEL_PATH)
    return _ARTEFACTO_CACHE


def validar_y_predecir(payload: dict) -> tuple[dict, int]:
    """Valida las 5 variables del vehículo, ejecuta predict_proba y aplica Strategy."""
    fuente = payload.get('entradas') if isinstance(payload.get('entradas'), dict) else payload
    try:
        tamano = int(fuente['tamano_vehiculo'])
        suciedad = int(fuente['nivel_suciedad'])
        dias = int(fuente['dias_sin_lavar'])
        pelo = _parsear_booleano(fuente.get('tiene_pelo_mascota', False))
        tiempo = int(fuente['tiempo_disponible_min'])
    except (KeyError, TypeError, ValueError) as exc:
        return (
            {
                'error': (
                    'Faltan campos o formato inválido. Se requieren: tamano_vehiculo (1-4), '
                    'nivel_suciedad (1-5), dias_sin_lavar (>=0), tiene_pelo_mascota y '
                    'tiempo_disponible_min (>0).'
                ),
                'detalle': str(exc),
            },
            400,
        )

    if not (1 <= tamano <= 4):
        return {'error': "El campo 'tamano_vehiculo' debe estar entre 1 y 4."}, 400
    if not (1 <= suciedad <= 5):
        return {'error': "El campo 'nivel_suciedad' debe estar entre 1 y 5."}, 400
    if dias < 0:
        return {'error': "El campo 'dias_sin_lavar' no puede ser negativo."}, 400
    if tiempo <= 0:
        return {'error': "El campo 'tiempo_disponible_min' debe ser mayor a 0."}, 400

    entrada = {
        'tamano_vehiculo': tamano,
        'nivel_suciedad': suciedad,
        'dias_sin_lavar': dias,
        'tiene_pelo_mascota': pelo,
        'tiempo_disponible_min': tiempo,
    }

    artefacto = obtener_artefacto()
    modelo = artefacto['model']
    features = artefacto['features']
    clases = [str(c) for c in modelo.classes_]

    fila_df = pd.DataFrame([{
        'tamano_vehiculo': tamano,
        'nivel_suciedad': suciedad,
        'dias_sin_lavar': dias,
        'tiene_pelo_mascota': 1 if pelo else 0,
        'tiempo_disponible_min': tiempo,
    }])[features]

    probs = modelo.predict_proba(fila_df)[0]
    pares = sorted(
        zip(clases, probs),
        key=lambda item: float(item[1]),
        reverse=True,
    )

    prediccion_original = pares[0][0]
    confianza_maxima = round(float(pares[0][1]), 4)
    ranking_alternativas = [
        {'paquete': nombre, 'probabilidad': round(float(prob), 4)}
        for nombre, prob in pares
    ]

    clase_final = prediccion_original
    corregido_por_reglas = False
    explicaciones: list[str] = []

    for strategy in _REGLAS:
        nueva_clase, cambio, explicacion = strategy.evaluar(entrada, clase_final)
        if cambio:
            clase_final = nueva_clase
            corregido_por_reglas = True
            if explicacion:
                explicaciones.append(explicacion)

    explicacion_final = (
        ' '.join(explicaciones)
        if corregido_por_reglas
        else (
            f"El modelo recomendó '{prediccion_original}' con "
            f"{confianza_maxima * 100:.1f}% de confianza sin requerir corrección por reglas operativas."
        )
    )

    return (
        {
            'servicio': 'ms-recomendador',
            'clase_recomendada': clase_final,
            'prediccion_original_modelo': prediccion_original,
            'confianza': confianza_maxima,
            'corregido_por_reglas': corregido_por_reglas,
            'explicacion_regla': explicacion_final,
            'ranking_alternativas': ranking_alternativas,
            'version_modelo': artefacto.get('version', '1.0.0'),
        },
        200,
    )


class RecomendadorHandler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, format: str, *args) -> None:
        sys.stdout.write(f"[ms-recomendador] {self.address_string()} - {format % args}\n")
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
                    'servicio': 'ms-recomendador',
                    'estado': 'ok',
                    'modelo': MODEL_PATH.name,
                    'version': artefacto.get('version', '1.0.0'),
                    'clases': [str(c) for c in artefacto['model'].classes_],
                },
            )
            return
        self._send_json(404, {'error': f'Ruta no encontrada en ms-recomendador: {ruta}'})

    def do_POST(self) -> None:
        ruta = self.path.split('?', 1)[0].rstrip('/') or '/'
        if ruta not in ('/sugerir', '/recomendar', '/api/sugerir'):
            self._send_json(404, {'error': f'Ruta no encontrada en ms-recomendador: {ruta}'})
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

        respuesta, status = validar_y_predecir(payload)
        self._send_json(status, respuesta)


def main() -> None:
    obtener_artefacto()
    server = ThreadingHTTPServer((HOST, PORT), RecomendadorHandler)
    print(f'[ms-recomendador] Escuchando en http://{HOST}:{PORT} (modelo: {MODEL_PATH})')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
