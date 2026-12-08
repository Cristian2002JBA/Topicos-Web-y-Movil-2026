import 'package:flutter_test/flutter_test.dart';
import 'package:autolavado_app/controllers/autolavado_controller.dart';
import 'package:autolavado_app/main.dart';
import 'package:autolavado_app/models/paquete_servicio.dart';
import 'package:autolavado_app/services/api_client.dart';

class _FakeApiClient extends ApiClient {
  _FakeApiClient() : super(initialBaseUrl: 'http://127.0.0.1:8000');

  @override
  Future<List<PaqueteServicio>> obtenerCatalogo({String? query}) async {
    return const [
      PaqueteServicio(
        id: 1,
        codigo: 'express',
        nombre: 'Lavado Express Exterior',
        descripcion: 'Enjuague a presión y secado rápido.',
        precio: 120.0,
        duracionMinutos: 20,
        incluyeInterior: false,
        incluyeEncerado: false,
      ),
    ];
  }
}

void main() {
  testWidgets('Renderiza las 4 pestañas principales de AutolavadoApp', (WidgetTester tester) async {
    final apiClient = _FakeApiClient();
    final controller = AutolavadoController(apiClient: apiClient);

    await tester.pumpWidget(AutolavadoApp(controller: controller));
    await tester.pumpAndSettle();

    expect(find.text('Autolavado Inteligente'), findsOneWidget);
    expect(find.text('Lavado Express Exterior'), findsOneWidget);
    expect(find.text('Catálogo'), findsOneWidget);
    expect(find.text('Recomendar'), findsOneWidget);
    expect(find.text('Consultar Folio'), findsOneWidget);
    expect(find.text('Asistente'), findsOneWidget);
  });
}
