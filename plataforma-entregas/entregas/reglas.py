"""Reglas de asignacion de transporte por distancia y peso."""

LIMITES = {
    "dron": (15.0, 2.5),
    "bicicleta": (7.0, 8.0),
    "moto": (40.0, 25.0),
}


def elegir_medio(km: float, kg: float) -> dict:
    if kg > LIMITES["moto"][1] or km > LIMITES["moto"][0]:
        return {"medio": "camioneta", "motivo": "excede capacidad de moto (>25 kg o >40 km)"}
    if km <= 3.0 and kg <= LIMITES["dron"][1]:
        return {"medio": "dron", "motivo": "envio corto y ligero apto para dron (<=3 km, <=2.5 kg)"}
    if km <= LIMITES["bicicleta"][0] and kg <= LIMITES["bicicleta"][1]:
        return {"medio": "bicicleta", "motivo": "rango urbano corto (<=7 km, <=8 kg)"}
    return {"medio": "moto", "motivo": "rango medio dentro de limite de moto (<=40 km, <=25 kg)"}
