"""
Script reproducible de entrenamiento del modelo de Machine Learning (.joblib)
para el Recomendador de Paquetes de Servicio de Autolavado.

Genera un dataset sintético coherente de 800 registros (600+ requeridos),
entrena un RandomForestClassifier y serializa el artefacto en:
    ml/recomendador_autolavado.joblib
con las llaves: 'model', 'features', 'classes' y 'version'.
"""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

FEATURES = [
    'tamano_vehiculo',
    'nivel_suciedad',
    'dias_sin_lavar',
    'tiene_pelo_mascota',
    'tiempo_disponible_min',
]

CLASSES = [
    'express',
    'basico',
    'detallado_interior',
    'premium_completo',
]

MODEL_VERSION = '1.0.0'
DEFAULT_JOBLIB_PATH = Path(__file__).resolve().parent / 'recomendador_autolavado.joblib'


def generar_dataset_sintetico(n_samples: int = 800, seed: int = 42) -> pd.DataFrame:
    """
    Genera un dataset sintético reproducible sobre el estado de vehículos que acuden
    al autolavado y el paquete históricamente seleccionado según sus características.
    """
    rng = np.random.default_rng(seed)

    registros = []
    for _ in range(n_samples):
        tamano = int(rng.integers(1, 5))              # 1: Compacto, 2: Sedán, 3: SUV, 4: Pickup/Van
        suciedad = int(rng.integers(1, 6))            # 1 (polvo ligero) a 5 (lodo extremo)
        dias = int(rng.integers(1, 61))               # 1 a 60 días sin lavar
        pelo_mascota = int(rng.choice([0, 1], p=[0.65, 0.35]))
        tiempo = int(rng.choice([15, 20, 25, 35, 45, 55, 65, 75, 90, 110, 120, 140]))

        # Lógica de etiquetado histórico basada principalmente en la condición física del vehículo
        # (lo cual permite que casos de borde operativos sean corregidos por las reglas Strategy)
        puntaje_intensidad = (suciedad * 18) + (dias * 1.4) + (tamano * 8) + (pelo_mascota * 22)

        if suciedad >= 4 and dias >= 25 and tamano >= 3:
            paquete = 'premium_completo'
        elif suciedad == 5 and dias >= 18:
            paquete = 'premium_completo'
        elif pelo_mascota == 1 and (suciedad >= 3 or dias >= 14):
            paquete = 'detallado_interior'
        elif suciedad >= 4 and dias < 18:
            paquete = 'detallado_interior'
        elif suciedad == 1 and dias <= 10 and pelo_mascota == 0 and tiempo <= 40:
            paquete = 'express'
        elif puntaje_intensidad < 52:
            paquete = 'express'
        elif puntaje_intensidad < 92:
            paquete = 'basico'
        elif puntaje_intensidad < 130:
            paquete = 'detallado_interior'
        else:
            paquete = 'premium_completo'

        registros.append({
            'tamano_vehiculo': tamano,
            'nivel_suciedad': suciedad,
            'dias_sin_lavar': dias,
            'tiene_pelo_mascota': pelo_mascota,
            'tiempo_disponible_min': tiempo,
            'paquete_objetivo': paquete,
        })

    return pd.DataFrame(registros)


def entrenar_y_guardar_modelo(output_path: Path | None = None) -> dict:
    """
    Entrena el RandomForestClassifier y guarda el diccionario serializado en .joblib.
    Retorna el diccionario guardado.
    """
    ruta_destino = Path(output_path) if output_path else DEFAULT_JOBLIB_PATH
    ruta_destino.parent.mkdir(parents=True, exist_ok=True)

    df = generar_dataset_sintetico(n_samples=800, seed=42)
    X = df[FEATURES]
    y = df['paquete_objetivo']

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=120,
        max_depth=10,
        min_samples_leaf=2,
        random_state=42,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)

    artefacto = {
        'model': clf,
        'features': FEATURES,
        'classes': [str(c) for c in clf.classes_],
        'version': MODEL_VERSION,
        'metrics': {
            'accuracy': round(float(acc), 4),
            'n_samples': len(df),
        },
    }

    joblib.dump(artefacto, ruta_destino)
    print(f"[ML] Dataset sintético generado: {len(df)} filas.")
    print(f"[ML] Exactitud en conjunto de prueba (Accuracy): {acc:.4f}")
    print(f"[ML] Reporte de clasificación:\n{classification_report(y_test, y_pred)}")
    print(f"[ML] Modelo guardado exitosamente en: {ruta_destino}")
    return artefacto


if __name__ == '__main__':
    entrenar_y_guardar_modelo()

