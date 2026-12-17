"""Microservicio de pedidos con contingencia (Plan B) cuando falla recomendar."""

from itertools import count
import os
import threading
import time

from flask import Flask, jsonify, request
import requests

app = Flask(__name__)

RECOMENDAR_URL = os.getenv("RECOMENDAR_URL", "http://recomendar:8002").rstrip("/")
TIMEOUT_IA = float(os.getenv("RECOMENDAR_TIMEOUT", "3.0"))

# shortcut: almacenamiento en RAM para practica de microservicios; migrar a PostgreSQL en produccion.
_lock = threading.Lock()
_secuencia = count(1001)
_ordenes = []


def _consultar_ia(datos: dict) -> tuple[dict | None, str | None]:
    try:
        resp = requests.post(f"{RECOMENDAR_URL}/sugerir", json=datos, timeout=TIMEOUT_IA)
    except requests.RequestException:
        return None, "Plan B: servicio de recomendacion no disponible"
    if resp.status_code != 200:
        return None, f"Plan B: recomendador respondio HTTP {resp.status_code}"
    return resp.json(), None


@app.get("/salud")
def salud():
    with _lock:
        total = len(_ordenes)
    return jsonify({
        "servicio": "pedidos",
        "estado": "ok",
        "recomendar_url": RECOMENDAR_URL,
        "pedidos_registrados": total,
    })


@app.post("/pedidos")
def crear_pedido():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"error": "cuerpo JSON invalido"}), 400

    modelo = datos.get("modelo") or "arbol"
    ia, error_ia = _consultar_ia(datos)

    if ia is not None:
        medio = ia.get("medio", "camioneta")
        motivo = ia.get("motivo", "Sugerido por IA")
        preferido = ia.get("preferido_por_modelo")
        corregido = bool(ia.get("corregido_por_reglas", False))
        plan_b = False
    else:
        medio = "camioneta"
        motivo = error_ia
        preferido = None
        corregido = False
        plan_b = True

    with _lock:
        folio = f"ENV-{next(_secuencia):04d}"
        orden = {
            "folio": folio,
            "medio": medio,
            "motivo": motivo,
            "modelo": modelo,
            "preferido_por_modelo": preferido,
            "corregido_por_reglas": corregido,
            "plan_b": plan_b,
            "creado_en": time.strftime("%Y-%m-%d %H:%M:%S"),
            "paquete": {
                "distancia_km": datos.get("distancia_km"),
                "peso_kg": datos.get("peso_kg"),
                "hora_salida": datos.get("hora_salida"),
            },
        }
        _ordenes.append(orden)

    salida = dict(orden)
    if ia is not None:
        salida["detalle_ia"] = ia
    return jsonify(salida), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001)
