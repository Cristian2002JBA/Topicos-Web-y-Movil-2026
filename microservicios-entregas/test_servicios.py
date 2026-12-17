"""Pruebas rapidas de reglas, validacion y Plan B para microservicios-entregas."""

import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "recomendar"))

from reglas import es_posible


def _cargar_modulo(nombre: str, ruta: Path):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    paquete = json.loads((ROOT / "paquete.json").read_text(encoding="utf-8"))

    # 1. Reglas de negocio (hora 3 veta dron y acepta moto)
    assert not es_posible("dron", paquete)
    assert es_posible("moto", paquete)
    assert not es_posible("moto", {**paquete, "refrigerado": 1})
    assert es_posible("camioneta", {**paquete, "refrigerado": 1})

    # 2. Recomendar (si Flask esta disponible en el entorno)
    try:
        import flask  # noqa: F401
    except ImportError:
        print("OK reglas (Flask no instalado en este entorno; se omiten pruebas HTTP)")
        return

    rec = _cargar_modulo("rec_app", ROOT / "recomendar" / "app.py")
    client_rec = rec.app.test_client()

    r_ok = client_rec.post("/sugerir", json=paquete)
    assert r_ok.status_code == 200, r_ok.get_json()
    body = r_ok.get_json()
    assert body["medio"] == "moto" and body["corregido_por_reglas"] is True

    # Validacion estricta de negativos y hora fuera de rango
    assert client_rec.post("/sugerir", json={**paquete, "peso_kg": -1}).status_code == 400
    assert client_rec.post("/sugerir", json={**paquete, "hora_salida": 99}).status_code == 400

    # 3. Pedidos Plan B cuando recomendar falla
    ped = _cargar_modulo("ped_app", ROOT / "pedidos" / "app.py")
    client_ped = ped.app.test_client()
    with patch.object(ped.requests, "post", side_effect=ped.requests.ConnectionError("down")):
        r_planb = client_ped.post("/pedidos", json=paquete)
    assert r_planb.status_code == 201
    pb = r_planb.get_json()
    assert pb["plan_b"] is True and pb["medio"] == "camioneta" and pb["folio"].startswith("ENV-")

    print("OK reglas, /sugerir (validacion + hora 3) y /pedidos (Plan B)")


if __name__ == "__main__":
    main()
