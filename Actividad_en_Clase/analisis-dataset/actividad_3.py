"""Actividad 3: Anatomia de los errores."""

from pathlib import Path
import sys
import joblib
import pandas as pd
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parents[2] / "proyectos" / "dataset-medios"
sys.path.insert(0, str(BASE_DIR))

from entrenar_arbol import CATEGORICAS, NUMERICAS, OBJETIVO
from usar_modelo import es_posible


def main():
    datos = pd.read_csv(BASE_DIR / "envios_medios.csv")
    _, x_pr, _, y_pr = train_test_split(
        datos[NUMERICAS + CATEGORICAS], datos[OBJETIVO], test_size=0.2, stratify=datos[OBJETIVO], random_state=42
    )
    modelo = joblib.load(BASE_DIR / "modelo_medios.joblib")
    df = x_pr.assign(real=y_pr, predicho=modelo.predict(x_pr))
    err = df[df["real"] != df["predicho"]]

    print("=== Actividad 3: Anatomia de los errores ===")
    print(f"Prueba: {len(df)} | Aciertos: {len(df) - len(err)} ({1 - len(err) / len(df):.1%}) | Errores: {len(err)}")
    print("\nConfusiones (Real -> Predicho):")
    for (real, pred), cant in err.groupby(["real", "predicho"]).size().sort_values(ascending=False).items():
        print(f"  {real:10s} -> {pred:10s}: {cant:3d} ({cant / len(err):.1%})")

    moto_dron = err[(err["real"] == "moto") & (err["predicho"] == "dron")]
    noche = ((moto_dron["hora_salida"] < 6) | (moto_dron["hora_salida"] >= 21)).sum()
    corregidos = moto_dron.apply(lambda r: not es_posible("dron", r), axis=1).sum()
    print(f"\nMoto -> Dron: {len(moto_dron)} | noche={noche} ({noche / len(moto_dron):.1%}) | corregidos por reglas={corregidos} ({corregidos / len(moto_dron):.1%})")

    moto_bici = err[(err["real"] == "moto") & (err["predicho"] == "bicicleta")]
    bici_ok = df[(df["real"] == "bicicleta") & (df["predicho"] == "bicicleta")]
    print(f"Moto -> Bici: {len(moto_bici)} | max_dist={moto_bici['distancia_km'].max():.2f} km (>7km: {(moto_bici['distancia_km'] > 7).any()})")
    comp = pd.DataFrame({
        "Bici OK": [bici_ok["distancia_km"].mean(), bici_ok["peso_kg"].mean(), bici_ok["fragil"].mean() * 100, (bici_ok["clima"] == "lluvia").mean() * 100, (bici_ok["trafico"] == "alto").mean() * 100],
        "Moto->Bici": [moto_bici["distancia_km"].mean(), moto_bici["peso_kg"].mean(), moto_bici["fragil"].mean() * 100, (moto_bici["clima"] == "lluvia").mean() * 100, (moto_bici["trafico"] == "alto").mean() * 100],
    }, index=["dist_km", "peso_kg", "%fragil", "%lluvia", "%trafico_alto"])
    print("\nComparativa Bici OK vs Moto->Bici:")
    print(comp.round(2))

    assert len(df) == 2000 and len(err) > 0


if __name__ == "__main__":
    main()
