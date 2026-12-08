"""
Script de inicialización de datos (seed) para poblar db.sqlite3 con:
1. Los 4 paquetes oficiales del catálogo de Autolavado.
2. Órdenes de ejemplo representativas (incluyendo el folio demostrativo LAV-8F3A12).

Puede ejecutarse como:
    python manage.py seed_catalogo
o directamente:
    python -m lavados.seed
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django  # noqa: E402
django.setup()

from lavados.models import OrdenLavado, PaqueteServicio  # noqa: E402
from lavados.recommender_service import RecomendadorAutolavadoService  # noqa: E402
from lavados.repositories import (  # noqa: E402
    PAQUETES_CATALOGO_INICIAL,
    CatalogoRepository,
    OrdenLavadoRepository,
)


ORDENES_DEMO = [
    {
        'folio': 'LAV-8F3A12',
        'nombre_cliente': 'Juan Pérez',
        'placas': 'ABC-123-A',
        'entradas': {
            'tamano_vehiculo': 3,
            'nivel_suciedad': 5,
            'dias_sin_lavar': 35,
            'tiene_pelo_mascota': False,
            'tiempo_disponible_min': 20,
        },
    },
    {
        'folio': 'LAV-4C9B21',
        'nombre_cliente': 'María Fernanda Gómez',
        'placas': 'JKL-789-B',
        'entradas': {
            'tamano_vehiculo': 2,
            'nivel_suciedad': 2,
            'dias_sin_lavar': 10,
            'tiene_pelo_mascota': True,
            'tiempo_disponible_min': 75,
        },
    },
    {
        'folio': 'LAV-7D2E90',
        'nombre_cliente': 'Roberto Hernández',
        'placas': 'TRK-554-Z',
        'entradas': {
            'tamano_vehiculo': 4,
            'nivel_suciedad': 5,
            'dias_sin_lavar': 12,
            'tiene_pelo_mascota': False,
            'tiempo_disponible_min': 120,
        },
    },
]


def ejecutar_seed() -> None:
    """Inserta o actualiza los 4 paquetes de servicio y las órdenes de demostración."""
    print('[Seed] Poblando catálogo de paquetes de servicio...')
    for datos in PAQUETES_CATALOGO_INICIAL:
        paquete, creado = PaqueteServicio.objects.update_or_create(
            codigo=datos['codigo'],
            defaults=datos,
        )
        accion = 'Creado' if creado else 'Actualizado'
        print(f"  - [{accion}] {paquete.codigo}: {paquete.nombre} (${paquete.precio} MXN)")

    recomendador = RecomendadorAutolavadoService()
    print('[Seed] Generando órdenes de demostración con modelo .joblib + Reglas Strategy...')

    for demo in ORDENES_DEMO:
        existente = OrdenLavado.objects.filter(folio=demo['folio']).first()
        if existente:
            existente.delete()

        recomendacion = recomendador.recomendar(demo['entradas'])
        paquete = CatalogoRepository.obtener_por_codigo(recomendacion['clase_recomendada'])
        orden = OrdenLavadoRepository.crear_orden(
            nombre_cliente=demo['nombre_cliente'],
            placas=demo['placas'],
            entradas=demo['entradas'],
            recomendacion=recomendacion,
            paquete_servicio=paquete,
            folio_forzado=demo['folio'],
        )
        print(
            f"  - Orden {orden.folio} ({orden.nombre_cliente}): "
            f"ML='{orden.paquete_predicho_modelo}' -> Final='{orden.paquete_final_recomendado}' "
            f"| Corregido={orden.corregido_por_reglas}"
        )

    print('[Seed] Proceso completado con éxito.')


if __name__ == '__main__':
    ejecutar_seed()

