"""
Servicio del Asistente Inteligente para el Comprador (Proyecto 2 — Autolavado).

Implementa:
1. Carga singleton/caché del clasificador de intenciones 'ml/modelo_asistente.joblib'
   (TfidfVectorizer + LogisticRegression).
2. Patrón de Diseño GoF **Adapter** (`AsistenteRespuestaAdapter`) que traduce la
   salida cruda del clasificador (intención + confianza) combinada con datos vivos
   de SQLite (`CatalogoRepository` y `OrdenLavadoRepository`) hacia el contrato JSON
   uniforme que consume la interfaz de chat en Flutter.

Regla de arquitectura:
Este asistente NO sustituye al recomendador del Proyecto 1 ni adivina paquetes;
orienta al comprador, consulta datos reales y remite al recomendador oficial
(`POST /api/recomendar/`) cuando el usuario solicita una recomendación.
"""
from pathlib import Path
import joblib
from django.conf import settings

from ml.train_assistant import extraer_folio, normalizar_texto
from .repositories import CatalogoRepository, OrdenLavadoRepository

UMBRAL_CONFIANZA_MINIMA = 0.35


class AsistenteRespuestaAdapter:
    """
    Patrón Adapter (GoF):
    Adapta la predicción cruda del clasificador NLP (`intencion`, `confianza`) y
    las consultas a los repositorios (`CatalogoRepository`, `OrdenLavadoRepository`)
    al contrato JSON uniforme esperado por la vista de chat en Flutter.
    """

    def adaptar(
        self,
        intencion: str,
        confianza: float,
        mensaje: str,
        folio_detectado: str | None,
    ) -> dict:
        confianza_redondeada = round(float(confianza), 4)

        # Si hay un folio explícito en el mensaje y no preguntó por explicación,
        # priorizamos consultar el folio real en la base de datos.
        intencion_efectiva = intencion
        if folio_detectado and intencion_efectiva not in ('consulta_folio', 'explicar_recomendacion'):
            intencion_efectiva = 'consulta_folio'

        # Si la confianza es baja y no se detectó un folio válido, clasificar fuera de dominio.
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

        orden = OrdenLavadoRepository.obtener_por_folio(folio_detectado)
        if not orden:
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

        contrato = orden.to_contract_dict()
        paquete = contrato['paquete_detalle']
        rec = contrato['recomendacion']

        if rec['corregido_por_reglas']:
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
            f"Orden {orden.folio} a nombre de {orden.nombre_cliente} (placas {orden.placas}): "
            f"tiene asignado el paquete '{paquete['nombre']}' (${paquete['precio']:.2f} MXN, "
            f"{paquete['duracion_minutos']} min).{detalle_regla}"
        )

        return {
            'intencion': 'consulta_folio',
            'confianza': confianza,
            'respuesta': respuesta,
            'folio_consultado': orden.folio,
            'accion_sugerida': 'consulta_folio',
            'datos_relacionados': contrato,
        }

    def _construir_respuesta_catalogo(self, confianza: float) -> dict:
        paquetes = list(CatalogoRepository.listar_paquetes(''))
        paquetes_dict = [p.to_dict() for p in paquetes]

        lineas = []
        for p in paquetes_dict:
            extras = []
            if p['incluye_interior']:
                extras.append('incluye interior')
            else:
                extras.append('solo exterior')
            if p['incluye_encerado']:
                extras.append('encerado y chasis')
            lineas.append(
                f"- {p['nombre']} ({p['codigo']}): ${p['precio']:.2f} MXN, "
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
            orden = OrdenLavadoRepository.obtener_por_folio(folio_detectado)
            if orden:
                contrato = orden.to_contract_dict()
                rec = contrato['recomendacion']
                if rec['corregido_por_reglas']:
                    respuesta = (
                        f"En la orden {orden.folio}, el modelo RandomForest predijo originalmente "
                        f"'{rec['prediccion_original_modelo']}' ({rec['confianza'] * 100:.1f}% de confianza), "
                        f"pero la recomendación final cambió a '{rec['clase_recomendada']}'. "
                        f"Explicación exacta registrada: {rec['explicacion_regla']}"
                    )
                else:
                    respuesta = (
                        f"En la orden {orden.folio}, el modelo RandomForest predijo "
                        f"'{rec['clase_recomendada']}' con {rec['confianza'] * 100:.1f}% de confianza "
                        f"y no se activó ninguna corrección por reglas: {rec['explicacion_regla']}"
                    )
                return {
                    'intencion': 'explicar_recomendacion',
                    'confianza': confianza,
                    'respuesta': respuesta,
                    'folio_consultado': orden.folio,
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


class AsistenteAutolavadoService:
    """
    Servicio encargado de:
    1. Cargar en memoria (singleton/caché) el artefacto 'ml/modelo_asistente.joblib'.
    2. Clasificar la intención del mensaje del comprador usando TF-IDF + LogisticRegression.
    3. Delegar en AsistenteRespuestaAdapter para generar la respuesta uniforme con datos vivos.
    """

    _artefacto_cache: dict | None = None

    def __init__(self, adapter: AsistenteRespuestaAdapter | None = None):
        self.adapter = adapter or AsistenteRespuestaAdapter()

    @classmethod
    def obtener_artefacto_modelo(cls) -> dict:
        """
        Carga el archivo modelo_asistente.joblib una sola vez en memoria.
        Si aún no existe en disco, ejecuta el entrenamiento automáticamente.
        """
        if cls._artefacto_cache is None:
            ruta_modelo = Path(
                getattr(
                    settings,
                    'ML_ASSISTANT_MODEL_PATH',
                    Path(settings.BASE_DIR) / 'ml' / 'modelo_asistente.joblib',
                )
            )
            if not ruta_modelo.exists():
                from ml.train_assistant import entrenar_y_guardar_asistente
                cls._artefacto_cache = entrenar_y_guardar_asistente(ruta_modelo)
            else:
                cls._artefacto_cache = joblib.load(ruta_modelo)
        return cls._artefacto_cache

    def responder(self, mensaje: str) -> dict:
        """
        Clasifica el mensaje del usuario y retorna la respuesta adaptada para Flutter.
        """
        folio_detectado = extraer_folio(mensaje)
        texto_normalizado = normalizar_texto(mensaje)

        artefacto = self.obtener_artefacto_modelo()
        pipeline = artefacto['pipeline']
        clases = [str(c) for c in pipeline.classes_]

        probabilidades = pipeline.predict_proba([texto_normalizado])[0]
        indice_max = int(probabilidades.argmax())
        intencion_predicha = clases[indice_max]
        confianza = float(probabilidades[indice_max])

        return self.adapter.adaptar(
            intencion=intencion_predicha,
            confianza=confianza,
            mensaje=mensaje,
            folio_detectado=folio_detectado,
        )
