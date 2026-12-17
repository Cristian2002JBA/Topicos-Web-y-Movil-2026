from django.test import TestCase


class EntregasViewsTests(TestCase):
    def test_estado_y_hola(self):
        self.assertEqual(self.client.get("/entregas/hola/").status_code, 200)
        res = self.client.get("/entregas/estado/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["version"], 1)

    def test_cotizar_reglas_y_validacion(self):
        self.assertEqual(self.client.get("/entregas/cotizar/?km=2&kg=1.5").json()["medio"], "dron")
        self.assertEqual(self.client.get("/entregas/cotizar/?km=2&kg=4").json()["medio"], "bicicleta")
        self.assertEqual(self.client.get("/entregas/cotizar/?km=15&kg=10").json()["medio"], "moto")
        self.assertEqual(self.client.get("/entregas/cotizar/?km=5&kg=30").json()["medio"], "camioneta")
        for bad in ("?km=-1&kg=2", "?km=nan&kg=2", "?km=inf&kg=2", "?km=abc&kg=2", ""):
            self.assertEqual(self.client.get(f"/entregas/cotizar/{bad}").status_code, 400)

    def test_registrar_y_consultar_pedido(self):
        res = self.client.post("/entregas/pedidos/", {"destino": "Centro Historico"})
        self.assertEqual(res.status_code, 201)
        folio = res.json()["folio"]
        seg = self.client.get(f"/entregas/pedidos/{folio}/")
        self.assertEqual(seg.status_code, 200)
        self.assertEqual(seg.json()["destino"], "Centro Historico")

    def test_destino_largo_devuelve_400(self):
        res = self.client.post("/entregas/pedidos/", {"destino": "x" * 201})
        self.assertEqual(res.status_code, 400)
