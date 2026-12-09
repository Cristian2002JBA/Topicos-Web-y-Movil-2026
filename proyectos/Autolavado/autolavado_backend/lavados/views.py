"""
Controladores HTTP de la API REST (integrados al Patrón Front Controller).
Exponen los endpoints JSON consumidos por la aplicación móvil Flutter:
- GET  /api/catalogo/?q=texto
- GET  /api/catalogo/<int:pk>/
- POST /api/recomendar/
- GET  /api/ordenes/<str:folio>/
- GET  /api/ordenes/
- POST /api/asistente/

Soporta dos modos de ejecución:
- Monolito (sin RECOMENDAR_SERVICE_URL): invoca servicios locales (.joblib) en proceso.
- Microservicio ms-catalogo-ordenes (con RECOMENDAR_SERVICE_URL): delega la inferencia
  vía HTTP a ms-recomendador con timeout corto y activa Plan B si el recomendador falla.
"""
import json
import os
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import requests

from .reglas import (
    ReglaLodoPesadoPickupStrategy,
    ReglaPeloMascotaStrategy,
    ReglaTiempoLimiteStrategy,
)
from .repositories import CatalogoRepository, OrdenLavadoRepository


def _recomendar_plan_b(entradas: dict, motivo_fallo: str) -> dict:
    """
    Contingencia (Plan B) cuando ms-recomendador no responde en modo microservicios.
    Parte de la clase base 'basico' y aplica las 3 reglas operativas Strategy
    en memoria, garantizando que el cliente siga obteniendo su orden y folio.
    """
    clase_final = 'basico'
    explicaciones: list[str] = []
    reglas = [
        ReglaTiempoLimiteStrategy(),
        ReglaPeloMascotaStrategy(),
        ReglaLodoPesadoPickupStrategy(),
    ]

    for strategy in reglas:
        nueva_clase, cambio, explicacion = strategy.evaluar(entradas, clase_final)
        if cambio:
            clase_final = nueva_clase
            if explicacion:
                explicaciones.append(explicacion)

    detalle_reglas = ' '.join(explicaciones)
    explicacion = (
        f"Plan B activado ({motivo_fallo}). Se asignó '{clase_final}' "
        f"mediante reglas operativas locales sin depender del servicio ML."
    )
    if detalle_reglas:
        explicacion = f'{explicacion} {detalle_reglas}'

    return {
        'clase_recomendada': clase_final,
        'prediccion_original_modelo': 'plan_b_sin_ml',
        'confianza': 0.0,
        'corregido_por_reglas': True,
        'explicacion_regla': explicacion,
        'ranking_alternativas': [
            {
                'paquete': clase_final,
                'probabilidad': 0.0,
            }
        ],
        'version_modelo': 'plan_b',
    }


_HTTP_SESSION = requests.Session()
_HTTP_SESSION.trust_env = False


def _obtener_recomendacion(entradas: dict) -> tuple[dict, bool, str]:
    """
    Obtiene la recomendación del monolito local o del microservicio ms-recomendador.
    Retorna (resultado_recomendacion, plan_b_activado, origen_recomendacion).
    """
    url_recomendador = os.getenv('RECOMENDAR_SERVICE_URL', '').strip().rstrip('/')
    if not url_recomendador:
        from .recommender_service import RecomendadorAutolavadoService

        servicio_recomendador = RecomendadorAutolavadoService()
        return servicio_recomendador.recomendar(entradas), False, 'monolito_local'

    timeout_segundos = float(os.getenv('RECOMENDAR_TIMEOUT', '3.0'))
    try:
        resp = _HTTP_SESSION.post(
            f'{url_recomendador}/sugerir',
            json=entradas,
            timeout=timeout_segundos,
        )
    except requests.RequestException as exc:
        return (
            _recomendar_plan_b(entradas, f'ms-recomendador no disponible: {exc.__class__.__name__}'),
            True,
            'plan_b_local',
        )

    if resp.status_code != 200:
        return (
            _recomendar_plan_b(entradas, f'ms-recomendador respondió HTTP {resp.status_code}'),
            True,
            'plan_b_local',
        )

    try:
        data = resp.json()
    except ValueError:
        return (
            _recomendar_plan_b(entradas, 'ms-recomendador devolvió JSON inválido'),
            True,
            'plan_b_local',
        )

    return data, False, 'ms-recomendador'


def _parsear_booleano(valor) -> bool:
    """Convierte valores bool, int (0/1) o cadenas ('true'/'false'/'1'/'0') a booleano."""
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)):
        return int(valor) != 0
    if isinstance(valor, str):
        return valor.strip().lower() in ('true', '1', 'si', 'sí', 'yes')
    return False


@require_http_methods(['GET'])
def catalogo_list_view(request: HttpRequest) -> JsonResponse:
    """
    GET /api/catalogo/?q=texto
    Lista todos los paquetes de servicio o los filtra según el parámetro ?q=.
    """
    query = request.GET.get('q', '')
    paquetes = CatalogoRepository.filtrar_por_busqueda(query)
    data = [paquete.to_dict() for paquete in paquetes]
    return JsonResponse(data, safe=False, status=200)


@require_http_methods(['GET'])
def catalogo_detail_view(request: HttpRequest, pk: int) -> JsonResponse:
    """
    GET /api/catalogo/<int:pk>/
    Devuelve el detalle de un paquete de servicio específico por su ID.
    """
    paquete = CatalogoRepository.obtener_por_id(pk)
    if not paquete:
        return JsonResponse(
            {'error': f'No se encontró el paquete de servicio con ID {pk}.'},
            status=404,
        )
    return JsonResponse(paquete.to_dict(), status=200)


@csrf_exempt
@require_http_methods(['POST'])
def recomendar_y_crear_orden_view(request: HttpRequest) -> JsonResponse:
    """
    POST /api/recomendar/
    Recibe JSON con los datos del cliente y las 5 variables de entrada del vehículo
    (soporta formato plano o anidado dentro de la llave 'entradas').
    Ejecuta el modelo RandomForest (.joblib) + cadena de reglas Strategy,
    registra la OrdenLavado en SQLite con folio único (LAV-XXXXXX) y devuelve
    el contrato JSON completo con código HTTP 201.
    """
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'El cuerpo de la petición no contiene un JSON válido.'},
            status=400,
        )

    nombre_cliente = str(payload.get('nombre_cliente', '')).strip()
    placas = str(payload.get('placas', '')).strip().upper()

    if not nombre_cliente:
        return JsonResponse(
            {'error': "El campo 'nombre_cliente' es obligatorio."},
            status=400,
        )
    if not placas:
        return JsonResponse(
            {'error': "El campo 'placas' es obligatorio."},
            status=400,
        )

    fuente_entradas = payload.get('entradas') if isinstance(payload.get('entradas'), dict) else payload

    try:
        tamano_vehiculo = int(fuente_entradas['tamano_vehiculo'])
        nivel_suciedad = int(fuente_entradas['nivel_suciedad'])
        dias_sin_lavar = int(fuente_entradas['dias_sin_lavar'])
        tiene_pelo_mascota = _parsear_booleano(fuente_entradas.get('tiene_pelo_mascota', False))
        tiempo_disponible_min = int(fuente_entradas['tiempo_disponible_min'])
    except (KeyError, TypeError, ValueError) as exc:
        return JsonResponse(
            {
                'error': (
                    'Faltan campos de entrada o su formato es inválido. Se requieren: '
                    'tamano_vehiculo (1-4), nivel_suciedad (1-5), dias_sin_lavar (>=0), '
                    'tiene_pelo_mascota (bool/0/1) y tiempo_disponible_min (>0).'
                ),
                'detalle': str(exc),
            },
            status=400,
        )

    if not (1 <= tamano_vehiculo <= 4):
        return JsonResponse(
            {'error': "El campo 'tamano_vehiculo' debe estar entre 1 (Compacto) y 4 (Pickup/Van)."},
            status=400,
        )
    if not (1 <= nivel_suciedad <= 5):
        return JsonResponse(
            {'error': "El campo 'nivel_suciedad' debe estar en la escala de 1 a 5."},
            status=400,
        )
    if dias_sin_lavar < 0:
        return JsonResponse(
            {'error': "El campo 'dias_sin_lavar' no puede ser negativo."},
            status=400,
        )
    if tiempo_disponible_min <= 0:
        return JsonResponse(
            {'error': "El campo 'tiempo_disponible_min' debe ser mayor a 0 minutos."},
            status=400,
        )

    entradas = {
        'tamano_vehiculo': tamano_vehiculo,
        'nivel_suciedad': nivel_suciedad,
        'dias_sin_lavar': dias_sin_lavar,
        'tiene_pelo_mascota': tiene_pelo_mascota,
        'tiempo_disponible_min': tiempo_disponible_min,
    }

    resultado_recomendacion, plan_b, origen = _obtener_recomendacion(entradas)

    codigo_recomendado = resultado_recomendacion['clase_recomendada']
    paquete_servicio = CatalogoRepository.obtener_por_codigo(codigo_recomendado)
    if not paquete_servicio:
        return JsonResponse(
            {'error': f"El paquete recomendado '{codigo_recomendado}' no existe en el catálogo."},
            status=500,
        )

    orden = OrdenLavadoRepository.crear_orden(
        nombre_cliente=nombre_cliente,
        placas=placas,
        entradas=entradas,
        recomendacion=resultado_recomendacion,
        paquete_servicio=paquete_servicio,
    )

    respuesta = orden.to_contract_dict()
    if os.getenv('RECOMENDAR_SERVICE_URL', '').strip() or plan_b:
        respuesta['plan_b'] = plan_b
        respuesta['origen_recomendacion'] = origen
        respuesta['recomendacion']['plan_b'] = plan_b

    return JsonResponse(respuesta, status=201)


@require_http_methods(['GET'])
def orden_por_folio_view(request: HttpRequest, folio: str) -> JsonResponse:
    """
    GET /api/ordenes/<str:folio>/
    Consulta una orden registrada por su folio único (ej. LAV-8F3A12).
    """
    orden = OrdenLavadoRepository.obtener_por_folio(folio)
    if not orden:
        return JsonResponse(
            {'error': f"No se encontró ninguna orden registrada con el folio '{folio}'."},
            status=404,
        )
    return JsonResponse(orden.to_contract_dict(), status=200)


@require_http_methods(['GET'])
def ordenes_recientes_view(request: HttpRequest) -> JsonResponse:
    """
    GET /api/ordenes/
    Lista las órdenes de lavado más recientes registradas en SQLite.
    """
    ordenes = OrdenLavadoRepository.listar_recientes(limite=25)
    data = [orden.to_contract_dict() for orden in ordenes]
    return JsonResponse(data, safe=False, status=200)


@csrf_exempt
@require_http_methods(['POST'])
def asistente_chat_view(request: HttpRequest) -> JsonResponse:
    """
    POST /api/asistente/
    Recibe {"mensaje": "..."}, valida que no venga vacío, ejecuta el clasificador
    de intenciones (.joblib) junto con AsistenteRespuestaAdapter y retorna el JSON uniforme.
    """
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'El cuerpo de la petición no contiene un JSON válido.'},
            status=400,
        )

    mensaje = str(payload.get('mensaje', '')).strip()
    if not mensaje:
        return JsonResponse(
            {'error': "El campo 'mensaje' es obligatorio y no puede estar vacío."},
            status=400,
        )

    from .assistant_service import AsistenteAutolavadoService

    servicio_asistente = AsistenteAutolavadoService()
    respuesta_adaptada = servicio_asistente.responder(mensaje)
    return JsonResponse(respuesta_adaptada, status=200)

