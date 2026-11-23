"""
Servicio de Recomendación Híbrido (Machine Learning + Reglas de Negocio).
Implementa:
1. Carga singleton/caché del artefacto 'ml/recomendador_autolavado.joblib'.
2. Patrón de Diseño GoF **Strategy** para evaluar reglas operativas pos-predicción
   sin cadenas rígidas de if/elif acopladas al controlador.
"""
from abc import ABC, abstractmethod
from pathlib import Path
import joblib
import pandas as pd
from django.conf import settings


class ReglaLavadoStrategy(ABC):
    """
    Interfaz abstracta del Patrón Strategy (GoF) para reglas de negocio pos-predicción.
    Cada estrategia concreta encapsula una política operativa del autolavado.
    """

    @abstractmethod
    def evaluar(self, entrada: dict, clase_actual: str) -> tuple[str, bool, str]:
        """
        Evalúa si la recomendación actual debe modificarse según las condiciones de entrada.

        Args:
            entrada: Diccionario con las 5 variables del vehículo y del cliente.
            clase_actual: Código del paquete actualmente seleccionado ('express', 'basico', etc.).

        Returns:
            Tupla (nueva_clase, fue_corregido, explicacion_regla).
        """
        raise NotImplementedError


class ReglaTiempoLimiteStrategy(ReglaLavadoStrategy):
    """
    Regla 1: Si tiempo_disponible_min < 30 y la clase predicha no es 'express',
    corrige la decisión a 'express' (ningún servicio con lavado interior cabe en menos de 30 min).
    """

    def evaluar(self, entrada: dict, clase_actual: str) -> tuple[str, bool, str]:
        tiempo = int(entrada['tiempo_disponible_min'])
        if tiempo < 30 and clase_actual != 'express':
            explicacion = (
                f"Regla de tiempo aplicada: el cliente solo dispone de {tiempo} min "
                f"(menor a 30 min), por lo que se cambió '{clase_actual}' a 'express'."
            )
            return 'express', True, explicacion
        return clase_actual, False, ''


class ReglaPeloMascotaStrategy(ReglaLavadoStrategy):
    """
    Regla 2: Si tiene_pelo_mascota == True, tiempo_disponible_min >= 60 y la clase predicha
    es 'express' o 'basico', corrige la decisión a 'detallado_interior' (el aspirado básico
    no retira pelo incrustado).
    """

    def evaluar(self, entrada: dict, clase_actual: str) -> tuple[str, bool, str]:
        tiene_pelo = bool(entrada['tiene_pelo_mascota'])
        tiempo = int(entrada['tiempo_disponible_min'])
        if tiene_pelo and tiempo >= 60 and clase_actual in ('express', 'basico'):
            explicacion = (
                f"Regla de pelo de mascota aplicada: se detectó pelo de mascota en tapicería "
                f"y el cliente dispone de {tiempo} min (>= 60 min), por lo que se cambió "
                f"'{clase_actual}' a 'detallado_interior' (el aspirado básico no retira pelo incrustado)."
            )
            return 'detallado_interior', True, explicacion
        return clase_actual, False, ''


class ReglaLodoPesadoPickupStrategy(ReglaLavadoStrategy):
    """
    Regla 3: Si tamano_vehiculo >= 3 (SUV/Pickup), nivel_suciedad == 5,
    tiempo_disponible_min >= 100 y la clase predicha no es 'premium_completo',
    corrige la decisión a 'premium_completo' (requiere lavado de chasis y descontaminado).
    """

    def evaluar(self, entrada: dict, clase_actual: str) -> tuple[str, bool, str]:
        tamano = int(entrada['tamano_vehiculo'])
        suciedad = int(entrada['nivel_suciedad'])
        tiempo = int(entrada['tiempo_disponible_min'])
        if (
            tamano >= 3
            and suciedad == 5
            and tiempo >= 100
            and clase_actual != 'premium_completo'
        ):
            explicacion = (
                f"Regla de lodo pesado en SUV/Pickup aplicada: vehículo de tamaño {tamano} "
                f"con nivel de suciedad 5 y {tiempo} min disponibles (>= 100 min), por lo que "
                f"se cambió '{clase_actual}' a 'premium_completo' (requiere lavado de chasis y descontaminado)."
            )
            return 'premium_completo', True, explicacion
        return clase_actual, False, ''


class RecomendadorAutolavadoService:
    """
    Servicio de dominio/aplicación encargado de:
    1. Cargar en memoria (singleton/caché) el artefacto .joblib entrenado con scikit-learn.
    2. Ejecutar predict_proba para obtener la clase más probable y el ranking completo.
    3. Aplicar en orden las estrategias de negocio (ReglaLavadoStrategy).
    """

    _artefacto_cache: dict | None = None

    def __init__(self, strategies: list[ReglaLavadoStrategy] | None = None):
        # Cadena ordenada de reglas operativas pos-predicción
        self.strategies: list[ReglaLavadoStrategy] = strategies or [
            ReglaTiempoLimiteStrategy(),
            ReglaPeloMascotaStrategy(),
            ReglaLodoPesadoPickupStrategy(),
        ]

    @classmethod
    def obtener_artefacto_modelo(cls) -> dict:
        """
        Carga el archivo .joblib una sola vez en memoria (caché singleton).
        Si el archivo aún no existe en disco, ejecuta el entrenamiento automáticamente.
        """
        if cls._artefacto_cache is None:
            ruta_modelo = Path(getattr(settings, 'ML_MODEL_PATH', ''))
            if not ruta_modelo.exists():
                from ml.train_model import entrenar_y_guardar_modelo
                cls._artefacto_cache = entrenar_y_guardar_modelo(ruta_modelo)
            else:
                cls._artefacto_cache = joblib.load(ruta_modelo)
        return cls._artefacto_cache

    def recomendar(self, entrada: dict) -> dict:
        """
        Ejecuta la predicción del RandomForestClassifier y posteriormente evalúa
        en orden las reglas de negocio Strategy.
        """
        artefacto = self.obtener_artefacto_modelo()
        modelo = artefacto['model']
        features = artefacto['features']
        clases = [str(c) for c in modelo.classes_]

        fila_df = pd.DataFrame([{
            'tamano_vehiculo': int(entrada['tamano_vehiculo']),
            'nivel_suciedad': int(entrada['nivel_suciedad']),
            'dias_sin_lavar': int(entrada['dias_sin_lavar']),
            'tiene_pelo_mascota': 1 if bool(entrada['tiene_pelo_mascota']) else 0,
            'tiempo_disponible_min': int(entrada['tiempo_disponible_min']),
        }])[features]

        probabilidades = modelo.predict_proba(fila_df)[0]

        pares_ordenados = sorted(
            zip(clases, probabilidades),
            key=lambda item: float(item[1]),
            reverse=True,
        )

        prediccion_original = pares_ordenados[0][0]
        confianza_maxima = round(float(pares_ordenados[0][1]), 4)

        ranking_alternativas = [
            {
                'paquete': nombre_clase,
                'probabilidad': round(float(prob), 4),
            }
            for nombre_clase, prob in pares_ordenados
        ]

        # Evaluar cadena de estrategias pos-predicción en orden
        clase_final = prediccion_original
        corregido_por_reglas = False
        explicaciones: list[str] = []

        for strategy in self.strategies:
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

        return {
            'clase_recomendada': clase_final,
            'prediccion_original_modelo': prediccion_original,
            'confianza': confianza_maxima,
            'corregido_por_reglas': corregido_por_reglas,
            'explicacion_regla': explicacion_final,
            'ranking_alternativas': ranking_alternativas,
            'version_modelo': artefacto.get('version', '1.0.0'),
        }

