"""
Reglas de negocio pos-predicción implementadas con el Patrón de Diseño GoF Strategy.
Cada estrategia concreta encapsula una política operativa del autolavado que evalúa
y corrige (si corresponde) la predicción estadística del modelo RandomForest (.joblib).
"""
from abc import ABC, abstractmethod


class ReglaLavadoStrategy(ABC):
    """
    Interfaz abstracta del Patrón Strategy (GoF) para reglas de negocio pos-predicción.
    Cada estrategia concreta encapsula una política operativa del autolavado.
    """

    @abstractmethod
    def evaluar(self, entrada: dict, clase_actual: str) -> tuple[str, bool, str]:
        """
        Evalúa si la recomendación actual debe modificarse según las condiciones de entrada.

        Args:
            entrada: Diccionario con las 5 variables del vehículo y del cliente.
            clase_actual: Código del paquete actualmente seleccionado ('express', 'basico', etc.).

        Returns:
            Tupla (nueva_clase, fue_corregido, explicacion_regla).
        """
        raise NotImplementedError


class ReglaTiempoLimiteStrategy(ReglaLavadoStrategy):
    """
    Regla 1: Si tiempo_disponible_min < 30 y la clase predicha no es 'express',
    corrige la decisión a 'express' (ningún servicio con lavado interior cabe en menos de 30 min).
    """

    def evaluar(self, entrada: dict, clase_actual: str) -> tuple[str, bool, str]:
        tiempo = int(entrada['tiempo_disponible_min'])
        if tiempo < 30 and clase_actual != 'express':
            explicacion = (
                f"Regla de tiempo aplicada: el cliente solo dispone de {tiempo} min "
                f"(menor a 30 min), por lo que se cambió '{clase_actual}' a 'express'."
            )
            return 'express', True, explicacion
        return clase_actual, False, ''


class ReglaPeloMascotaStrategy(ReglaLavadoStrategy):
    """
    Regla 2: Si tiene_pelo_mascota == True, tiempo_disponible_min >= 60 y la clase predicha
    es 'express' o 'basico', corrige la decisión a 'detallado_interior' (el aspirado básico
    no retira pelo incrustado).
    """

    def evaluar(self, entrada: dict, clase_actual: str) -> tuple[str, bool, str]:
        tiene_pelo = bool(entrada['tiene_pelo_mascota'])
        tiempo = int(entrada['tiempo_disponible_min'])
        if tiene_pelo and tiempo >= 60 and clase_actual in ('express', 'basico'):
            explicacion = (
                f"Regla de pelo de mascota aplicada: se detectó pelo de mascota en tapicería "
                f"y el cliente dispone de {tiempo} min (>= 60 min), por lo que se cambió "
                f"'{clase_actual}' a 'detallado_interior' (el aspirado básico no retira pelo incrustado)."
            )
            return 'detallado_interior', True, explicacion
        return clase_actual, False, ''


class ReglaLodoPesadoPickupStrategy(ReglaLavadoStrategy):
    """
    Regla 3: Si tamano_vehiculo >= 3 (SUV/Pickup), nivel_suciedad == 5,
    tiempo_disponible_min >= 100 y la clase predicha no es 'premium_completo',
    corrige la decisión a 'premium_completo' (requiere lavado de chasis y descontaminado).
    """

    def evaluar(self, entrada: dict, clase_actual: str) -> tuple[str, bool, str]:
        tamano = int(entrada['tamano_vehiculo'])
        suciedad = int(entrada['nivel_suciedad'])
        tiempo = int(entrada['tiempo_disponible_min'])
        if (
            tamano >= 3
            and suciedad == 5
            and tiempo >= 100
            and clase_actual != 'premium_completo'
        ):
            explicacion = (
                f"Regla de lodo pesado en SUV/Pickup aplicada: vehículo de tamaño {tamano} "
                f"con nivel de suciedad 5 y {tiempo} min disponibles (>= 100 min), por lo que "
                f"se cambió '{clase_actual}' a 'premium_completo' (requiere lavado de chasis y descontaminado)."
            )
            return 'premium_completo', True, explicacion
        return clase_actual, False, ''
