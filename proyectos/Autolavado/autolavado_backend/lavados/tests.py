"""
Suite de pruebas unitarias e integración para el backend del Autolavado.
Verifica:
1. Reglas de negocio pos-predicción (Patrón Strategy).
2. Repositorios de catálogo y órdenes (Patrón Repository).
3. Endpoints REST (/api/catalogo/, /api/recomendar/, /api/ordenes/<folio>/, /api/asistente/).
4. Contingencia Plan B en modo microservicios cuando ms-recomendador no responde.
"""
import json
import os
from unittest.mock import patch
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

    def test_post_recomendar_activa_plan_b_si_falla_ms_recomendador(self):
        payload = {
            'nombre_cliente': 'Ana López',
            'placas': 'XYZ-987-C',
            'tamano_vehiculo': 3,
            'nivel_suciedad': 5,
            'dias_sin_lavar': 25,
            'tiene_pelo_mascota': False,
            'tiempo_disponible_min': 20,
        }
        with patch.dict(
            os.environ,
            {
                'RECOMENDAR_SERVICE_URL': 'http://127.0.0.1:19999',
                'RECOMENDAR_TIMEOUT': '0.3',
            },
        ):
            resp = self.client.post(
                '/api/recomendar/',
                data=json.dumps(payload),
                content_type='application/json',
            )

        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertTrue(body['folio'].startswith('LAV-'))
        self.assertTrue(body['plan_b'])
        self.assertEqual(body['origen_recomendacion'], 'plan_b_local')
        self.assertEqual(body['recomendacion']['clase_recomendada'], 'express')
        self.assertEqual(body['recomendacion']['prediccion_original_modelo'], 'plan_b_sin_ml')
        self.assertTrue(body['recomendacion']['corregido_por_reglas'])
        self.assertIn('Plan B activado', body['recomendacion']['explicacion_regla'])

        resp_orden = self.client.get(f"/api/ordenes/{body['folio']}/")
        self.assertEqual(resp_orden.status_code, 200)
        self.assertEqual(resp_orden.json()['folio'], body['folio'])


class AsistenteEndpointsTestCase(TestCase):
    """Pruebas de integración del Asistente Inteligente (Proyecto 2) vía POST /api/asistente/."""

    def setUp(self):
        self.client = Client()
        CatalogoRepository.asegurar_catalogo_base()
        # Crear una orden real en SQLite para probar consultas y explicaciones por folio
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
        self.folio_real = resp.json()['folio']

    def _post_asistente(self, mensaje: str):
        return self.client.post(
            '/api/asistente/',
            data=json.dumps({'mensaje': mensaje}),
            content_type='application/json',
        )

    def test_mensaje_vacio_retorna_400(self):
        resp = self._post_asistente('   ')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('error', resp.json())

    def test_saludo_y_ayuda(self):
        resp = self._post_asistente('Hola buenos dias, que puedes hacer por mi?')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['intencion'], 'saludo_ayuda')
        self.assertGreaterEqual(data['confianza'], 0.35)
        self.assertIsNone(data['folio_consultado'])
        self.assertIsNone(data['accion_sugerida'])
        self.assertIn('Asistente', data['respuesta'])

    def test_consulta_folio_existente_e_inexistente(self):
        # Folio existente en SQLite
        resp_ok = self._post_asistente(f'Quiero revisar el estado de mi folio {self.folio_real}')
        self.assertEqual(resp_ok.status_code, 200)
        data_ok = resp_ok.json()
        self.assertEqual(data_ok['intencion'], 'consulta_folio')
        self.assertEqual(data_ok['folio_consultado'], self.folio_real)
        self.assertEqual(data_ok['accion_sugerida'], 'consulta_folio')
        self.assertEqual(data_ok['datos_relacionados']['folio'], self.folio_real)
        self.assertIn('Lavado Express Exterior', data_ok['respuesta'])

        # Folio inexistente
        resp_no = self._post_asistente('Puedes consultar el folio LAV-000000')
        self.assertEqual(resp_no.status_code, 200)
        data_no = resp_no.json()
        self.assertEqual(data_no['intencion'], 'consulta_folio')
        self.assertEqual(data_no['folio_consultado'], 'LAV-000000')
        self.assertFalse(data_no['datos_relacionados']['encontrado'])
        self.assertIn('No encontré', data_no['respuesta'])

    def test_consulta_catalogo_y_solicitar_recomendacion(self):
        # Pregunta de catálogo con datos vivos de SQLite
        resp_cat = self._post_asistente('Cuales son los precios y duracion de los paquetes del catalogo?')
        self.assertEqual(resp_cat.status_code, 200)
        data_cat = resp_cat.json()
        self.assertEqual(data_cat['intencion'], 'consulta_catalogo')
        self.assertEqual(data_cat['accion_sugerida'], 'catalogo')
        self.assertEqual(len(data_cat['datos_relacionados']['paquetes']), 4)
        self.assertIn('120.00', data_cat['respuesta'])

        # Solicitud de recomendación: debe remitir al recomendador sin inventar paquete
        resp_rec = self._post_asistente('Que paquete de lavado me recomiendas para mi camioneta?')
        self.assertEqual(resp_rec.status_code, 200)
        data_rec = resp_rec.json()
        self.assertEqual(data_rec['intencion'], 'solicitar_recomendacion')
        self.assertEqual(data_rec['accion_sugerida'], 'recomendar')
        self.assertIn('/api/recomendar/', data_rec['respuesta'])

    def test_explicar_recomendacion_con_folio(self):
        resp = self._post_asistente(f'Por que me salio express en el folio {self.folio_real}?')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['intencion'], 'explicar_recomendacion')
        self.assertEqual(data['folio_consultado'], self.folio_real)
        self.assertIn('20 min', data['respuesta'])

    def test_fuera_de_dominio_y_baja_confianza(self):
        resp_tema = self._post_asistente('Como va a estar el clima hoy y va a llover?')
        self.assertEqual(resp_tema.status_code, 200)
        data_tema = resp_tema.json()
        self.assertEqual(data_tema['intencion'], 'fuera_de_dominio')
        self.assertIsNone(data_tema['accion_sugerida'])

        resp_ruido = self._post_asistente('xyzqwerty asdfghjkl 999888')
        self.assertEqual(resp_ruido.status_code, 200)
        data_ruido = resp_ruido.json()
        self.assertEqual(data_ruido['intencion'], 'fuera_de_dominio')
        self.assertLess(data_ruido['confianza'], 0.35)

