"""Actividad 5: Balanceo del dataset y fuga de datos."""

from pathlib import Path
import sys
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import accuracy_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

BASE_DIR = Path(__file__).resolve().parents[2] / "proyectos" / "dataset-medios"
sys.path.insert(0, str(BASE_DIR))

from entrenar_arbol import CATEGORICAS, NUMERICAS, OBJETIVO
from usar_modelo import es_posible


def evaluar(x_tr, y_tr, x_pr, y_pr, nombre, class_weight=None):
    pipe = Pipeline([
        ("prep", ColumnTransformer([("num", "passthrough", NUMERICAS), ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAS)])),
        ("arbol", DecisionTreeClassifier(max_depth=8, min_samples_leaf=5, random_state=42, class_weight=class_weight)),
    ])
    pipe.fit(x_tr, y_tr)
    pred = pipe.predict(x_pr)
    imposibles = int(x_pr.assign(pred=pred).apply(lambda r: not es_posible(r["pred"], r), axis=1).sum())
    return {
        "Estrategia": nombre,
        "Train": len(x_tr),
        "Acc": f"{accuracy_score(y_pr, pred):.1%}",
        "Prec_dron": f"{precision_score(y_pr == 'dron', pred == 'dron', zero_division=0):.3f}",
        "Rec_dron": f"{recall_score(y_pr == 'dron', pred == 'dron', zero_division=0):.3f}",
        "Pred_dron": int((pred == "dron").sum()),
        "Imposibles": imposibles,
    }


def main():
    datos = pd.read_csv(BASE_DIR / "envios_medios.csv")
    x_tr, x_pr, y_tr, y_pr = train_test_split(
        datos[NUMERICAS + CATEGORICAS], datos[OBJETIVO], test_size=0.2, stratify=datos[OBJETIVO], random_state=42
    )
    df_tr = x_tr.assign(target=y_tr)
    min_c = int(df_tr["target"].value_counts()["dron"])
    max_c = int(df_tr["target"].value_counts()["moto"])

    df_under = pd.concat([g.sample(min_c, random_state=42) for _, g in df_tr.groupby("target")]).sample(frac=1.0, random_state=42)
    df_over = pd.concat([df_tr[df_tr["target"] != "dron"], df_tr[df_tr["target"] == "dron"].sample(max_c, replace=True, random_state=42)]).sample(frac=1.0, random_state=42)

    datos_leak = pd.concat([datos, datos[datos[OBJETIVO] == "dron"].sample(4000, replace=True, random_state=42)])
    x_tl, x_pl, y_tl, y_pl = train_test_split(
        datos_leak[NUMERICAS + CATEGORICAS], datos_leak[OBJETIVO], test_size=0.2, stratify=datos_leak[OBJETIVO], random_state=42
    )

    resultados = [
        evaluar(x_tr, y_tr, x_pr, y_pr, "Sin balancear"),
        evaluar(df_under[NUMERICAS + CATEGORICAS], df_under["target"], x_pr, y_pr, "Submuestreo"),
        evaluar(df_over[NUMERICAS + CATEGORICAS], df_over["target"], x_pr, y_pr, "Sobremuestreo"),
        evaluar(x_tr, y_tr, x_pr, y_pr, "class_weight=balanced", class_weight="balanced"),
        evaluar(x_tl, y_tl, x_pl, y_pl, "Trampa (leakage)"),
    ]

    print("=== Actividad 5: Balanceo del dataset ===")
    print(pd.DataFrame(resultados).to_string(index=False))
    assert len(resultados) == 5


if __name__ == "__main__":
    main()
