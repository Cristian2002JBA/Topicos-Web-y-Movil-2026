import 'package:flutter/material.dart';
import '../controllers/autolavado_controller.dart';
import 'catalogo_view.dart';
import 'chat_asistente_view.dart';
import 'consulta_folio_view.dart';
import 'formulario_recomendacion_view.dart';

/// Contenedor principal de la aplicación con barra de navegación inferior
/// y configuración en tiempo de ejecución de la URL base del servidor Django.
class HomeView extends StatefulWidget {
  final AutolavadoController controller;

  const HomeView({super.key, required this.controller});

  @override
  State<HomeView> createState() => _HomeViewState();
}

class _HomeViewState extends State<HomeView> {
  int _indiceActual = 0;

  void _mostrarDialogoConfigurarRed() {
    final textCtrl = TextEditingController(
      text: widget.controller.apiClient.baseUrl,
    );

    showDialog(
      context: context,
      builder: (ctx) {
        return AlertDialog(
          title: const Row(
            children: [
              Icon(Icons.settings_ethernet_rounded),
              SizedBox(width: 8),
              Expanded(child: Text('Configurar URL del Servidor')),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Ajusta la dirección base del backend Django en tiempo de ejecución:',
                style: TextStyle(fontSize: 13),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: textCtrl,
                decoration: const InputDecoration(
                  labelText: 'URL Base (sin /api al final)',
                  hintText: 'http://127.0.0.1:8000',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                children: [
                  ActionChip(
                    label: const Text('Web/Desktop (127.0.0.1:8000)'),
                    onPressed: () => textCtrl.text = 'http://127.0.0.1:8000',
                  ),
                  ActionChip(
                    label: const Text('Emulador Android (10.0.2.2:8000)'),
                    onPressed: () => textCtrl.text = 'http://10.0.2.2:8000',
                  ),
                ],
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Cancelar'),
            ),
            FilledButton(
              onPressed: () {
                widget.controller.apiClient.updateBaseUrl(textCtrl.text);
                widget.controller.cargarCatalogo();
                Navigator.pop(ctx);
                setState(() {});
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(
                    content: Text(
                      'URL actualizada a: ${widget.controller.apiClient.baseUrl}',
                    ),
                  ),
                );
              },
              child: const Text('Guardar y Conectar'),
            ),
          ],
        );
      },
    );
  }

  void _manejarAccionAsistente(String accion, String? folio) {
    setState(() {
      switch (accion) {
        case 'catalogo':
          _indiceActual = 0;
          break;
        case 'recomendar':
          _indiceActual = 1;
          break;
        case 'consulta_folio':
          _indiceActual = 2;
          break;
      }
    });

    if (accion == 'consulta_folio' && folio != null && folio.isNotEmpty) {
      widget.controller.buscarPorFolio(folio);
    }
  }

  @override
  Widget build(BuildContext context) {
    final paginas = [
      CatalogoView(
        controller: widget.controller,
        onIrARecomendar: () {
          setState(() {
            _indiceActual = 1;
          });
        },
      ),
      FormularioRecomendacionView(controller: widget.controller),
      ConsultaFolioView(controller: widget.controller),
      ChatAsistenteView(
        controller: widget.controller,
        onAccionSugerida: _manejarAccionAsistente,
      ),
    ];

    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Autolavado Inteligente',
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 18),
            ),
            Text(
              'API: ${widget.controller.apiClient.baseUrl}',
              style: const TextStyle(fontSize: 11),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Configurar URL del Servidor Django',
            onPressed: _mostrarDialogoConfigurarRed,
            icon: const Icon(Icons.settings_ethernet_rounded),
          ),
        ],
      ),
      body: IndexedStack(
        index: _indiceActual,
        children: paginas,
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _indiceActual,
        onDestinationSelected: (idx) {
          setState(() {
            _indiceActual = idx;
          });
        },
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.local_car_wash_outlined),
            selectedIcon: Icon(Icons.local_car_wash_rounded),
            label: 'Catálogo',
          ),
          NavigationDestination(
            icon: Icon(Icons.auto_awesome_outlined),
            selectedIcon: Icon(Icons.auto_awesome_rounded),
            label: 'Recomendar',
          ),
          NavigationDestination(
            icon: Icon(Icons.receipt_long_outlined),
            selectedIcon: Icon(Icons.receipt_long_rounded),
            label: 'Consultar Folio',
          ),
          NavigationDestination(
            icon: Icon(Icons.smart_toy_outlined),
            selectedIcon: Icon(Icons.smart_toy_rounded),
            label: 'Asistente',
          ),
        ],
      ),
    );
  }
}

