import 'package:flutter_test/flutter_test.dart';
import 'package:autolavado_app/controllers/autolavado_controller.dart';
import 'package:autolavado_app/main.dart';
import 'package:autolavado_app/services/api_client.dart';

void main() {
  testWidgets('Renderiza las 4 pestañas principales de AutolavadoApp', (WidgetTester tester) async {
    final apiClient = ApiClient(initialBaseUrl: 'http://127.0.0.1:8000');
    final controller = AutolavadoController(apiClient: apiClient);

    await tester.pumpWidget(AutolavadoApp(controller: controller));

    expect(find.text('Autolavado Inteligente'), findsOneWidget);
    expect(find.text('Catálogo'), findsOneWidget);
    expect(find.text('Recomendar'), findsOneWidget);
    expect(find.text('Consultar Folio'), findsOneWidget);
    expect(find.text('Asistente'), findsOneWidget);
  });
}

