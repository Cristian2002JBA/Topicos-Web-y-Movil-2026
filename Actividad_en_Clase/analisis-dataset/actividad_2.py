"""Actividad 2: La hora y el dron."""

from pathlib import Path
import sys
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


def guardar_grafica(ct_hora, carpeta):
    """Guarda PNG si matplotlib esta instalado; si no, genera SVG sin dependencias."""
    try:
        import matplotlib.pyplot as plt

        ax = ct_hora.plot(kind="bar", stacked=True, figsize=(10, 5), colormap="viridis")
        ax.set_title("Distribucion de medios por hora de salida")
        ax.set_xlabel("Hora de salida")
        ax.set_ylabel("Envios")
        plt.tight_layout()
        salida = carpeta / "distribucion_horas.png"
        ax.figure.savefig(salida, dpi=150)
        plt.close(ax.figure)
        return salida
    except ImportError:
        # shortcut: SVG sin matplotlib cuando el entorno no lo instala; instalar matplotlib si se exige PNG.
        colores = {"bicicleta": "#2a9d8f", "camioneta": "#264653", "dron": "#e9c46a", "moto": "#e76f51"}
        max_total = int(ct_hora.sum(axis=1).max())
        w, h, pad = 820, 360, 40
        bar_w = (w - 2 * pad) / len(ct_hora) - 4
        elementos = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">', '<rect width="100%" height="100%" fill="white"/>']
        for idx, (hora, fila) in enumerate(ct_hora.iterrows()):
            x = pad + idx * (bar_w + 4)
            y = h - pad
            for medio in ct_hora.columns:
                alto = (fila[medio] / max_total) * (h - 2 * pad - 20)
                y -= alto
                elementos.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{alto:.1f}" fill="{colores.get(medio, "#888")}"/>')
            elementos.append(f'<text x="{x + bar_w / 2:.1f}" y="{h - 18}" font-size="10" text-anchor="middle">{hora}</text>')
        elementos.append("</svg>")
        salida = carpeta / "distribucion_horas.svg"
        salida.write_text("\n".join(elementos), encoding="utf-8")
        return salida


def evaluar_arbol(datos, num_cols):
    x_tr, x_pr, y_tr, y_pr = train_test_split(
        datos[num_cols + CATEGORICAS], datos[OBJETIVO], test_size=0.2, stratify=datos[OBJETIVO], random_state=42
    )
    pipe = Pipeline([
        ("prep", ColumnTransformer([("num", "passthrough", num_cols), ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAS)])),
        ("arbol", DecisionTreeClassifier(max_depth=8, min_samples_leaf=5, random_state=42)),
    ])
    pipe.fit(x_tr, y_tr)
    pred = pipe.predict(x_pr)
    mask_noche = (x_pr["hora_salida"] < 6) | (x_pr["hora_salida"] >= 21)
    return accuracy_score(y_pr, pred), accuracy_score(y_pr[mask_noche], pred[mask_noche])


def main():
    datos = pd.read_csv(BASE_DIR / "envios_medios.csv")
    ct_hora = pd.crosstab(datos["hora_salida"], datos["medio_recomendado"])

    print("=== Actividad 2: La hora y el dron ===")
    print(f"Drones a las 3:00: {ct_hora.loc[3, 'dron']}")
    print(f"Horas sin drones: {ct_hora[ct_hora['dron'] == 0].index.tolist()}")
    noche = datos[(datos["hora_salida"] < 6) | (datos["hora_salida"] >= 21)]
    print(f"Envios de noche: {len(noche)} ({len(noche) / len(datos):.1%}) | dia: {len(datos) - len(noche)}")
    print("\nTransicion 19-21 h:")
    print(ct_hora.loc[[19, 20, 21], ["bicicleta", "moto", "camioneta", "dron"]])

    grafica = guardar_grafica(ct_hora, Path(__file__).resolve().parent)
    print(f"\nGrafica guardada en: {grafica.name}")

    datos["es_noche"] = ((datos["hora_salida"] < 6) | (datos["hora_salida"] >= 21)).astype(int)
    acc_base, acc_noche_base = evaluar_arbol(datos, NUMERICAS)
    acc_feat, acc_noche_feat = evaluar_arbol(datos, NUMERICAS + ["es_noche"])
    print(f"Exactitud global: base={acc_base:.2%} | con es_noche={acc_feat:.2%}")
    print(f"Exactitud nocturna: base={acc_noche_base:.2%} | con es_noche={acc_noche_feat:.2%}")

    assert ct_hora.loc[3, "dron"] == 0 and grafica.exists()


if __name__ == "__main__":
    main()
