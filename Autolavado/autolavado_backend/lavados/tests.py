"""
Suite de pruebas unitarias e integración para el backend del Autolavado.
Verifica:
1. Reglas de negocio pos-predicción (Patrón Strategy).
2. Repositorios de catálogo y órdenes (Patrón Repository).
3. Endpoints REST (/api/catalogo/, /api/recomendar/, /api/ordenes/<folio>/).
"""
import json
from django.test import Client, TestCase
from lavados.recommender_service import (
    RecomendadorAutolavadoService,
    ReglaLodoPesadoPickupStrategy,
    ReglaPeloMascotaStrategy,
    ReglaTiempoLimiteStrategy,
)
from lavados.repositories import CatalogoRepository


class StrategyRulesTestCase(TestCase):
    """Pruebas unitarias para las 3 estrategias de reglas de negocio."""

    def test_regla_tiempo_limite_corrige_a_express(self):
        regla = ReglaTiempoLimiteStrategy()
        entrada = {'tiempo_disponible_min': 20}
        nueva_clase, corregido, explicacion = regla.evaluar(entrada, 'premium_completo')
        self.assertEqual(nueva_clase, 'express')
        self.assertTrue(corregido)
        self.assertIn('20 min', explicacion)

    def test_regla_pelo_mascota_corrige_basico_a_detallado_interior(self):
        regla = ReglaPeloMascotaStrategy()
        entrada = {'tiene_pelo_mascota': True, 'tiempo_disponible_min': 65}
        nueva_clase, corregido, explicacion = regla.evaluar(entrada, 'basico')
        self.assertEqual(nueva_clase, 'detallado_interior')
        self.assertTrue(corregido)
        self.assertIn('detallado_interior', explicacion)

    def test_regla_lodo_pesado_pickup_corrige_a_premium_completo(self):
        regla = ReglaLodoPesadoPickupStrategy()
        entrada = {
            'tamano_vehiculo': 4,
            'nivel_suciedad': 5,
            'tiempo_disponible_min': 115,
        }
        nueva_clase, corregido, explicacion = regla.evaluar(entrada, 'detallado_interior')
        self.assertEqual(nueva_clase, 'premium_completo')
        self.assertTrue(corregido)
        self.assertIn('premium_completo', explicacion)


class ApiEndpointsTestCase(TestCase):
    """Pruebas de integración de los endpoints del Front Controller."""

    def setUp(self):
        self.client = Client()
        CatalogoRepository.asegurar_catalogo_base()

    def test_get_catalogo_y_busqueda(self):
        resp = self.client.get('/api/catalogo/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data), 4)

        resp_q = self.client.get('/api/catalogo/?q=encerado')
        self.assertEqual(resp_q.status_code, 200)
        filtrado = resp_q.json()
        self.assertEqual(len(filtrado), 1)
        self.assertEqual(filtrado[0]['codigo'], 'premium_completo')

    def test_post_recomendar_y_get_orden_por_folio(self):
        payload = {
            'nombre_cliente': 'Juan Pérez',
            'placas': 'ABC-123-A',
            'tamano_vehiculo': 3,
            'nivel_suciedad': 5,
            'dias_sin_lavar': 35,
            'tiene_pelo_mascota': False,
            'tiempo_disponible_min': 20,
        }
        resp = self.client.post(
            '/api/recomendar/',
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertTrue(body['folio'].startswith('LAV-'))
        self.assertEqual(body['recomendacion']['clase_recomendada'], 'express')
        self.assertEqual(body['recomendacion']['prediccion_original_modelo'], 'premium_completo')
        self.assertTrue(body['recomendacion']['corregido_por_reglas'])
        self.assertEqual(body['paquete_detalle']['codigo'], 'express')

        folio = body['folio']
        resp_orden = self.client.get(f'/api/ordenes/{folio}/')
        self.assertEqual(resp_orden.status_code, 200)
        self.assertEqual(resp_orden.json()['folio'], folio)

