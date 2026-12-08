"""
Servicio de Recomendación Híbrido (Machine Learning + Reglas de Negocio).
Implementa:
1. Carga singleton/caché del artefacto 'ml/recomendador_autolavado.joblib'.
2. Orquestación de las reglas operativas pos-predicción definidas con el Patrón
   Strategy en `lavados/reglas.py`, sin cadenas rígidas de if/elif en las vistas.
"""
from pathlib import Path
import joblib
import pandas as pd
from django.conf import settings

from .reglas import (
    ReglaLavadoStrategy,
    ReglaLodoPesadoPickupStrategy,
    ReglaPeloMascotaStrategy,
    ReglaTiempoLimiteStrategy,
)

__all__ = [
    'ReglaLavadoStrategy',
    'ReglaTiempoLimiteStrategy',
    'ReglaPeloMascotaStrategy',
    'ReglaLodoPesadoPickupStrategy',
    'RecomendadorAutolavadoService',
]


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
