"""Reglas operativas que filtran cualquier sugerencia de modelo ML."""

LIMITES = {
    "bicicleta": (8.0, 40.0, 7.0),
    "moto": (25.0, 90.0, 40.0),
    "camioneta": (1000.0, 3000.0, 1000.0),
    "dron": (2.5, 12.0, 15.0),
}


def es_posible(medio: str, paquete: dict) -> bool:
    max_peso, max_vol, max_dist = LIMITES[medio]
    if paquete["peso_kg"] > max_peso or paquete["volumen_l"] > max_vol or paquete["distancia_km"] > max_dist:
        return False
    if paquete["refrigerado"] and medio != "camioneta":
        return False
    if medio == "bicicleta" and paquete["zona_destino"] == "rural":
        return False
    if medio == "dron":
        es_noche = paquete["hora_salida"] < 6 or paquete["hora_salida"] >= 21
        if es_noche or paquete["clima"] != "despejado" or paquete["zona_destino"] == "centro":
            return False
    return True
