"""Actividad 1: El retrato del dataset."""

from pathlib import Path
import sys
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2] / "proyectos" / "dataset-medios"
sys.path.insert(0, str(BASE_DIR))

from usar_modelo import es_posible


def main():
    datos = pd.read_csv(BASE_DIR / "envios_medios.csv")

    print("=== Actividad 1: El retrato del dataset ===")
    print("\n1. Medios por clima (%):")
    print((pd.crosstab(datos["clima"], datos["medio_recomendado"], normalize="index") * 100).round(2))

    print("\n2. Medios por zona (%):")
    print((pd.crosstab(datos["zona_destino"], datos["medio_recomendado"], normalize="index") * 100).round(2))

    print("\n3. Resumen numerico por medio (min, median, max):")
    print(datos.groupby("medio_recomendado")[["distancia_km", "peso_kg", "volumen_l"]].agg(["min", "median", "max"]).round(2))

    bici_perif = datos[(datos["medio_recomendado"] == "bicicleta") & (datos["zona_destino"] == "periferia")]
    dist_perif = datos[datos["zona_destino"] == "periferia"]["distancia_km"]
    print(f"\n4. Bicicleta en periferia: {len(bici_perif)} envios | periferia > 7 km: {(dist_perif > 7.0).mean():.2%}")

    rotas = int((~datos.apply(lambda r: es_posible(r["medio_recomendado"], r), axis=1)).sum())
    print(f"5. Envios que rompen reglas en el CSV: {rotas} / {len(datos)}")

    cam_cortas = datos[(datos["medio_recomendado"] == "camioneta") & (datos["distancia_km"] < 2.0)]
    just = cam_cortas[(cam_cortas["refrigerado"] == 1) | (cam_cortas["peso_kg"] > 25.0) | (cam_cortas["volumen_l"] > 90.0)]
    print(
        f"6. Camionetas < 2 km: {len(cam_cortas)} | refrigerado={(cam_cortas['refrigerado'] == 1).sum()}, "
        f"peso>25={(cam_cortas['peso_kg'] > 25.0).sum()}, vol>90={(cam_cortas['volumen_l'] > 90.0).sum()} | "
        f"justificadas={len(just)} ({len(just) / len(cam_cortas):.1%}), otras={len(cam_cortas) - len(just)}"
    )

    assert len(datos) == 10000 and rotas == 0


if __name__ == "__main__":
    main()
