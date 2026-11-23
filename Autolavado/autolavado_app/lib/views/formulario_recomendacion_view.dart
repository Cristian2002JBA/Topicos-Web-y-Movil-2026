import 'package:flutter/material.dart';
import '../controllers/autolavado_controller.dart';
import '../models/orden_lavado.dart';
import 'resultado_confirmacion_view.dart';

/// Vista de Formulario de Recomendación y Registro de Orden:
/// Captura datos del cliente y las 5 variables de entrada (features) y consume
/// POST /api/recomendar/ para presentar la pantalla de confirmación.
class FormularioRecomendacionView extends StatefulWidget {
  final AutolavadoController controller;

  const FormularioRecomendacionView({
    super.key,
    required this.controller,
  });

  @override
  State<FormularioRecomendacionView> createState() =>
      _FormularioRecomendacionViewState();
}

class _FormularioRecomendacionViewState
    extends State<FormularioRecomendacionView> {
  final _formKey = GlobalKey<FormState>();
  final _nombreController = TextEditingController(text: 'Juan Pérez');
  final _placasController = TextEditingController(text: 'ABC-123-A');
  final _diasController = TextEditingController(text: '14');
  final _tiempoController = TextEditingController(text: '60');

  int _tamanoVehiculo = 2; // 1=Compacto, 2=Sedán, 3=SUV, 4=Pickup/Van
  int _nivelSuciedad = 3; // 1 a 5
  bool _tienePeloMascota = false;

  @override
  void dispose() {
    _nombreController.dispose();
    _placasController.dispose();
    _diasController.dispose();
    _tiempoController.dispose();
    super.dispose();
  }

  void _cargarCasoDemostrativo({
    required String cliente,
    required String placas,
    required int tamano,
    required int suciedad,
    required int dias,
    required bool peloMascota,
    required int tiempoMin,
  }) {
    setState(() {
      _nombreController.text = cliente;
      _placasController.text = placas;
      _tamanoVehiculo = tamano;
      _nivelSuciedad = suciedad;
      _diasController.text = dias.toString();
      _tienePeloMascota = peloMascota;
      _tiempoController.text = tiempoMin.toString();
    });
  }

  Future<void> _enviarFormulario() async {
    if (!_formKey.currentState!.validate()) return;

    final entradas = EntradasVehiculo(
      tamanoVehiculo: _tamanoVehiculo,
      nivelSuciedad: _nivelSuciedad,
      diasSinLavar: int.parse(_diasController.text.trim()),
      tienePeloMascota: _tienePeloMascota,
      tiempoDisponibleMin: int.parse(_tiempoController.text.trim()),
    );

    final orden = await widget.controller.solicitarRecomendacion(
      nombreCliente: _nombreController.text,
      placas: _placasController.text,
      entradas: entradas,
    );

    if (!mounted) return;

    if (orden != null) {
      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => ResultadoConfirmacionView(orden: orden),
        ),
      );
    } else if (widget.controller.errorRecomendacion != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: Colors.red.shade700,
          content: Text(widget.controller.errorRecomendacion!),
        ),
      );
    }
  }

  String _etiquetaSuciedad(int nivel) {
    switch (nivel) {
      case 1:
        return '1 - Polvo ligero';
      case 2:
        return '2 - Suciedad urbana moderada';
      case 3:
        return '3 - Suciedad media / lluvia';
      case 4:
        return '4 - Barro y manchas notorias';
      case 5:
        return '5 - Lodo extremo / manchas severas';
      default:
        return 'Nivel $nivel';
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) {
        final cargando = widget.controller.enviandoRecomendacion;
        return SingleChildScrollView(
          padding: const EdgeInsets.all(16.0),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // Botones de Casos de Prueba Rápidos para Demostración de Reglas Strategy
                Card(
                  color: Theme.of(context).colorScheme.surfaceContainerHighest,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(12.0),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Row(
                          children: [
                            Icon(Icons.science_outlined, size: 18),
                            SizedBox(width: 6),
                            Text(
                              'Casos Demostrativos (Autollenado para probar Reglas Strategy):',
                              style: TextStyle(
                                fontWeight: FontWeight.bold,
                                fontSize: 12,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          runSpacing: 6,
                          children: [
                            ActionChip(
                              avatar: const Icon(Icons.timer_off_outlined, size: 16),
                              label: const Text('Regla 1: SUV Lodo Extremo + 20 min'),
                              onPressed: () => _cargarCasoDemostrativo(
                                cliente: 'Juan Pérez',
                                placas: 'ABC-123-A',
                                tamano: 3,
                                suciedad: 5,
                                dias: 35,
                                peloMascota: false,
                                tiempoMin: 20,
                              ),
                            ),
                            ActionChip(
                              avatar: const Icon(Icons.pets_outlined, size: 16),
                              label: const Text('Regla 2: Pelo Mascota + 75 min'),
                              onPressed: () => _cargarCasoDemostrativo(
                                cliente: 'María Gómez',
                                placas: 'JKL-789-B',
                                tamano: 2,
                                suciedad: 2,
                                dias: 10,
                                peloMascota: true,
                                tiempoMin: 75,
                              ),
                            ),
                            ActionChip(
                              avatar: const Icon(Icons.terrain_outlined, size: 16),
                              label: const Text('Regla 3: Pickup Lodo Nivel 5 + 120 min'),
                              onPressed: () => _cargarCasoDemostrativo(
                                cliente: 'Roberto Hernández',
                                placas: 'TRK-554-Z',
                                tamano: 4,
                                suciedad: 5,
                                dias: 12,
                                peloMascota: false,
                                tiempoMin: 120,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),

                // Datos del cliente
                const Text(
                  '1. Datos del Cliente y Vehículo',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      flex: 3,
                      child: TextFormField(
                        controller: _nombreController,
                        decoration: const InputDecoration(
                          labelText: 'Nombre del cliente',
                          prefixIcon: Icon(Icons.person_outline),
                          border: OutlineInputBorder(),
                        ),
                        validator: (val) => (val == null || val.trim().isEmpty)
                            ? 'Ingresa el nombre del cliente'
                            : null,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      flex: 2,
                      child: TextFormField(
                        controller: _placasController,
                        textCapitalization: TextCapitalization.characters,
                        decoration: const InputDecoration(
                          labelText: 'Placas',
                          prefixIcon: Icon(Icons.pin_outlined),
                          border: OutlineInputBorder(),
                        ),
                        validator: (val) => (val == null || val.trim().isEmpty)
                            ? 'Ingresa las placas'
                            : null,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 20),

                // Tamaño de vehículo (1 a 4)
                const Text(
                  '2. Tamaño del Vehículo (tamano_vehiculo: 1 a 4)',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 8),
                SegmentedButton<int>(
                  segments: const [
                    ButtonSegment(
                      value: 1,
                      label: Text('1 • Compacto'),
                      icon: Icon(Icons.electric_car_outlined),
                    ),
                    ButtonSegment(
                      value: 2,
                      label: Text('2 • Sedán'),
                      icon: Icon(Icons.directions_car_outlined),
                    ),
                    ButtonSegment(
                      value: 3,
                      label: Text('3 • SUV'),
                      icon: Icon(Icons.airport_shuttle_outlined),
                    ),
                    ButtonSegment(
                      value: 4,
                      label: Text('4 • Pickup/Van'),
                      icon: Icon(Icons.fire_truck_outlined),
                    ),
                  ],
                  selected: {_tamanoVehiculo},
                  onSelectionChanged: (selection) {
                    setState(() {
                      _tamanoVehiculo = selection.first;
                    });
                  },
                ),
                const SizedBox(height: 20),

                // Nivel de suciedad (1 a 5)
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      '3. Nivel de Suciedad (1 a 5)',
                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                    ),
                    Chip(
                      label: Text(
                        _etiquetaSuciedad(_nivelSuciedad),
                        style: const TextStyle(fontWeight: FontWeight.bold),
                      ),
                    ),
                  ],
                ),
                Slider(
                  value: _nivelSuciedad.toDouble(),
                  min: 1,
                  max: 5,
                  divisions: 4,
                  label: _etiquetaSuciedad(_nivelSuciedad),
                  onChanged: (val) {
                    setState(() {
                      _nivelSuciedad = val.round();
                    });
                  },
                ),
                const SizedBox(height: 12),

                // Días sin lavar y Tiempo disponible
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _diasController,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Días sin lavar',
                          prefixIcon: Icon(Icons.calendar_month_outlined),
                          suffixText: 'días',
                          border: OutlineInputBorder(),
                        ),
                        validator: (val) {
                          final n = int.tryParse(val?.trim() ?? '');
                          if (n == null || n < 0) {
                            return 'Número >= 0';
                          }
                          return null;
                        },
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: TextFormField(
                        controller: _tiempoController,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Tiempo disponible',
                          prefixIcon: Icon(Icons.timer_outlined),
                          suffixText: 'min',
                          border: OutlineInputBorder(),
                        ),
                        validator: (val) {
                          final n = int.tryParse(val?.trim() ?? '');
                          if (n == null || n <= 0) {
                            return 'Minutos > 0';
                          }
                          return null;
                        },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),

                // Switch de presencia de pelo de mascota
                Card(
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: BorderSide(color: Colors.grey.shade300),
                  ),
                  child: SwitchListTile(
                    title: const Text(
                      'Presencia de pelo de mascota en asientos/alfombras',
                      style: TextStyle(fontWeight: FontWeight.w600),
                    ),
                    subtitle: const Text(
                      'Activa ReglaPeloMascotaStrategy si tiempo >= 60 min y el modelo predice express/básico',
                    ),
                    secondary: const Icon(Icons.pets_rounded),
                    value: _tienePeloMascota,
                    onChanged: (val) {
                      setState(() {
                        _tienePeloMascota = val;
                      });
                    },
                  ),
                ),
                const SizedBox(height: 24),

                if (widget.controller.errorRecomendacion != null)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12.0),
                    child: Text(
                      widget.controller.errorRecomendacion!,
                      style: TextStyle(
                        color: Colors.red.shade700,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),

                SizedBox(
                  height: 52,
                  child: FilledButton.icon(
                    onPressed: cargando ? null : _enviarFormulario,
                    icon: cargando
                        ? const SizedBox(
                            width: 20,
                            height: 20,
                            child: CircularProgressIndicator(
                              strokeWidth: 2.5,
                              color: Colors.white,
                            ),
                          )
                        : const Icon(Icons.auto_awesome_rounded),
                    label: Text(
                      cargando
                          ? 'Evaluando en servidor Django (.joblib + Reglas)...'
                          : 'Obtener Recomendación y Registrar Orden',
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                    ),
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}

