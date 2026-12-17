"""Actividad 4: Importancia de columnas y ablacion."""

from pathlib import Path
import sys
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

BASE_DIR = Path(__file__).resolve().parents[2] / "proyectos" / "dataset-medios"
sys.path.insert(0, str(BASE_DIR))

from entrenar_arbol import CATEGORICAS, NUMERICAS, OBJETIVO


def main():
    datos = pd.read_csv(BASE_DIR / "envios_medios.csv")
    x_tr, x_pr, y_tr, y_pr = train_test_split(
        datos[NUMERICAS + CATEGORICAS], datos[OBJETIVO], test_size=0.2, stratify=datos[OBJETIVO], random_state=42
    )
    modelo = joblib.load(BASE_DIR / "modelo_medios.joblib")
    imp_ind = pd.Series(
        modelo.named_steps["arbol"].feature_importances_,
        index=modelo.named_steps["preparacion"].get_feature_names_out(),
    )

    imp_col = {c: imp_ind.get(f"numericas__{c}", 0.0) for c in NUMERICAS}
    for c in CATEGORICAS:
        imp_col[c] = sum(v for k, v in imp_ind.items() if k.startswith(f"categoricas__{c}_"))
    serie_imp = pd.Series(imp_col).sort_values(ascending=False)

    print("=== Actividad 4: Importancia de columnas y ablacion ===")
    print("\nImportancia por columna original:")
    print(serie_imp.round(4))

    acc_base = accuracy_score(y_pr, modelo.predict(x_pr))
    print(f"\nExactitud base: {acc_base:.2%}")
    filas = []
    for col in NUMERICAS + CATEGORICAS:
        s_num = [c for c in NUMERICAS if c != col]
        s_cat = [c for c in CATEGORICAS if c != col]
        pipe = Pipeline([
            ("prep", ColumnTransformer([("num", "passthrough", s_num), ("cat", OneHotEncoder(handle_unknown="ignore"), s_cat)])),
            ("arbol", DecisionTreeClassifier(max_depth=8, min_samples_leaf=5, random_state=42)),
        ])
        pipe.fit(x_tr[s_num + s_cat], y_tr)
        acc = accuracy_score(y_pr, pipe.predict(x_pr[s_num + s_cat]))
        filas.append({"columna": col, "exactitud": f"{acc:.2%}", "delta": f"{acc - acc_base:+.2%}"})

    print("\nAblacion (quitando una columna):")
    print(pd.DataFrame(filas).to_string(index=False))

    assert abs(serie_imp.sum() - 1.0) < 1e-6


if __name__ == "__main__":
    main()
