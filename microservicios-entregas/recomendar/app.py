"""Microservicio de recomendacion ML con filtro de reglas de negocio."""

from functools import lru_cache
import math
from pathlib import Path

from flask import Flask, jsonify, request
import joblib
import pandas as pd

from reglas import es_posible

app = Flask(__name__)

DIR_MODELOS = Path(__file__).resolve().parent / "modelo"

CATALOGO = {
    "arbol": ("modelo_medios.joblib", "Arbol de decision", "arbol de decision"),
    "bosque": ("modelo_bosque.joblib", "Random Forest", "random forest"),
    "red": ("modelo_red.joblib", "Red neuronal MLP", "red neuronal"),
}

NUMERICOS = [
    "distancia_km", "peso_kg", "largo_cm", "ancho_cm", "alto_cm", "volumen_l",
    "fragil", "refrigerado", "valor_declarado_mxn", "hora_salida",
]
TEXTO = ["prioridad", "zona_destino", "clima", "trafico"]
COLUMNAS = NUMERICOS + TEXTO


@lru_cache(maxsize=4)
def cargar_modelo(clave: str):
    archivo, nombre, etiqueta = CATALOGO[clave]
    ruta = DIR_MODELOS / archivo
    if not ruta.exists():
        raise FileNotFoundError(f"falta archivo de modelo: {archivo}")
    return joblib.load(ruta), nombre, etiqueta


def _validar_paquete(datos: dict) -> tuple[dict | None, str | None]:
    faltantes = [c for c in COLUMNAS if c not in datos]
    if faltantes:
        return None, f"faltan campos: {', '.join(faltantes)}"

    paquete = dict(datos)
    for campo in NUMERICOS:
        try:
            valor = float(paquete[campo])
        except (TypeError, ValueError):
            return None, f"valor no numerico en {campo}"
        if not math.isfinite(valor) or valor < 0:
            return None, f"valor invalido en {campo}"
        paquete[campo] = valor

    if not (0 <= paquete["hora_salida"] <= 23):
        return None, "hora_salida debe estar entre 0 y 23"
    return paquete, None


@app.get("/salud")
def salud():
    return jsonify({"servicio": "recomendar", "estado": "ok", "modelos": list(CATALOGO)})


@app.post("/sugerir")
def sugerir():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"error": "cuerpo JSON invalido"}), 400

    clave = datos.get("modelo") or "arbol"
    if clave not in CATALOGO:
        return jsonify({"error": f"modelo desconocido: {clave}", "disponibles": list(CATALOGO)}), 400

    paquete, err = _validar_paquete(datos)
    if err:
        return jsonify({"error": err}), 400

    try:
        modelo, nombre, etiqueta = cargar_modelo(clave)
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 503

    probs = modelo.predict_proba(pd.DataFrame([paquete], columns=COLUMNAS))[0]
    ranking = sorted(
        [{"medio": str(m), "confianza": round(float(p), 3)} for m, p in zip(modelo.classes_, probs)],
        key=lambda x: -x["confianza"],
    )

    preferido = ranking[0]["medio"]
    elegido = next((r for r in ranking if es_posible(r["medio"], paquete)), None)

    if elegido is None:
        medio, motivo, corregido = "camioneta", "ningun medio sugerido cumplio reglas", True
    else:
        medio = elegido["medio"]
        corregido = medio != preferido
        motivo = f"{etiqueta}, confianza {elegido['confianza']:.0%}"
        if corregido:
            motivo += f"; se descarto {preferido} por reglas de negocio"

    return jsonify({
        "servicio": "recomendar",
        "medio": medio,
        "motivo": motivo,
        "preferido_por_modelo": preferido,
        "corregido_por_reglas": corregido,
        "modelo": clave,
        "modelo_nombre": nombre,
        "ranking": ranking,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8002)
