import 'package:flutter/material.dart';
import '../controllers/autolavado_controller.dart';
import 'resultado_confirmacion_view.dart';

/// Vista de Consulta por Folio:
/// El usuario ingresa un folio (ej. LAV-8F3A12), consume GET /api/ordenes/<folio>/
/// y visualiza el detalle completo de la orden registrada.
class ConsultaFolioView extends StatefulWidget {
  final AutolavadoController controller;

  const ConsultaFolioView({
    super.key,
    required this.controller,
  });

  @override
  State<ConsultaFolioView> createState() => _ConsultaFolioViewState();
}

class _ConsultaFolioViewState extends State<ConsultaFolioView> {
  final TextEditingController _folioController =
      TextEditingController(text: 'LAV-8F3A12');

  @override
  void dispose() {
    _folioController.dispose();
    super.dispose();
  }

  void _buscarFolio([String? folioExplicito]) {
    final texto = (folioExplicito ?? _folioController.text).trim();
    if (texto.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Ingresa un folio para consultar (ej. LAV-8F3A12).')),
      );
      return;
    }
    if (folioExplicito != null) {
      _folioController.text = folioExplicito;
    }
    widget.controller.buscarPorFolio(texto);
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) {
        final ctrl = widget.controller;
        return SingleChildScrollView(
          padding: const EdgeInsets.all(16.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Consulta de Orden por Folio Único',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 6),
              Text(
                'Ingresa el folio de tu orden (formato LAV-XXXXXX) para recuperar el registro desde SQLite:',
                style: TextStyle(color: Colors.grey.shade700),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _folioController,
                      textCapitalization: TextCapitalization.characters,
                      onSubmitted: (_) => _buscarFolio(),
                      decoration: InputDecoration(
                        labelText: 'Folio de Orden',
                        hintText: 'Ej. LAV-8F3A12',
                        prefixIcon: const Icon(Icons.qr_code_scanner_rounded),
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(14),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  SizedBox(
                    height: 54,
                    child: FilledButton.icon(
                      onPressed: ctrl.buscandoFolio ? null : () => _buscarFolio(),
                      icon: const Icon(Icons.search_rounded),
                      label: const Text('Consultar'),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  const Text(
                    'Folios de prueba (seed):',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                  ),
                  ActionChip(
                    label: const Text('LAV-8F3A12'),
                    onPressed: () => _buscarFolio('LAV-8F3A12'),
                  ),
                  ActionChip(
                    label: const Text('LAV-4C9B21'),
                    onPressed: () => _buscarFolio('LAV-4C9B21'),
                  ),
                  ActionChip(
                    label: const Text('LAV-7D2E90'),
                    onPressed: () => _buscarFolio('LAV-7D2E90'),
                  ),
                ],
              ),
              const SizedBox(height: 20),

              if (ctrl.buscandoFolio)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 48.0),
                  child: Center(
                    child: Column(
                      children: [
                        CircularProgressIndicator(),
                        SizedBox(height: 12),
                        Text('Consultando GET /api/ordenes/<folio>/...'),
                      ],
                    ),
                  ),
                )
              else if (ctrl.errorConsultaFolio != null)
                Card(
                  color: Colors.red.shade50,
                  child: Padding(
                    padding: const EdgeInsets.all(20.0),
                    child: Column(
                      children: [
                        Icon(Icons.error_outline, size: 42, color: Colors.red.shade700),
                        const SizedBox(height: 8),
                        Text(
                          ctrl.errorConsultaFolio!,
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            color: Colors.red.shade900,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ),
                  ),
                )
              else if (ctrl.ordenConsultada != null)
                TarjetaDetalleOrdenWidget(orden: ctrl.ordenConsultada!)
              else
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(28.0),
                    child: Column(
                      children: [
                        Icon(
                          Icons.manage_search_rounded,
                          size: 48,
                          color: Colors.grey.shade500,
                        ),
                        const SizedBox(height: 8),
                        const Text(
                          'Ingresa un folio y presiona "Consultar" para ver los detalles de la orden.',
                          textAlign: TextAlign.center,
                        ),
                      ],
                    ),
                  ),
                ),
            ],
          ),
        );
      },
    );
  }
}

