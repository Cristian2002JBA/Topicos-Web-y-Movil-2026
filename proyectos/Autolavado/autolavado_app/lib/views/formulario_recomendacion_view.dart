import 'package:flutter/material.dart';
import '../controllers/autolavado_controller.dart';
import '../models/orden_lavado.dart';
import '../theme/autolavado_theme.dart';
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
        return LayoutBuilder(
          builder: (context, constraints) {
            final esMovilEstrecho = constraints.maxWidth < 560;
            final esEscritorio = constraints.maxWidth >= 760;
            final padH = esEscritorio ? 24.0 : 16.0;
            final padVTop = esEscritorio ? 10.0 : 16.0;
            final cardPad = esEscritorio ? 12.0 : 18.0;
            final gapSection = esEscritorio ? 10.0 : 14.0;

            return SingleChildScrollView(
              padding: EdgeInsets.fromLTRB(padH, padVTop, padH, 20),
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 920),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        // Botones de Casos de Prueba Rápidos para Demostración de Reglas Strategy
                        Container(
                          padding: EdgeInsets.all(esEscritorio ? 10.0 : 14.0),
                          decoration: BoxDecoration(
                            color: AutolavadoColors.brandLavenderSoft,
                            borderRadius: BorderRadius.circular(18),
                            border: Border.all(
                              color: AutolavadoColors.brandLavender.withValues(alpha: 0.65),
                            ),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Row(
                                children: [
                                  Icon(
                                    Icons.science_outlined,
                                    size: 18,
                                    color: AutolavadoColors.brandIndigo,
                                  ),
                                  SizedBox(width: 8),
                                  Expanded(
                                    child: Text(
                                      'Casos Demostrativos (Autollenado para probar Reglas Strategy):',
                                      style: TextStyle(
                                        fontWeight: FontWeight.w700,
                                        fontSize: 12.5,
                                        color: AutolavadoColors.brandIndigoDark,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                              SizedBox(height: esEscritorio ? 6 : 10),
                              Wrap(
                                spacing: 8,
                                runSpacing: 6,
                                children: [
                                  ActionChip(
                                    visualDensity: esEscritorio ? VisualDensity.compact : VisualDensity.standard,
                                    avatar: const Icon(
                                      Icons.timer_off_outlined,
                                      size: 16,
                                      color: AutolavadoColors.brandIndigo,
                                    ),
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
                                    visualDensity: esEscritorio ? VisualDensity.compact : VisualDensity.standard,
                                    avatar: const Icon(
                                      Icons.pets_outlined,
                                      size: 16,
                                      color: AutolavadoColors.foamMagenta,
                                    ),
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
                                    visualDensity: esEscritorio ? VisualDensity.compact : VisualDensity.standard,
                                    avatar: const Icon(
                                      Icons.terrain_outlined,
                                      size: 16,
                                      color: AutolavadoColors.brandIndigo,
                                    ),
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
                        SizedBox(height: gapSection),

                        // Tarjeta 1: Datos del cliente
                        Card(
                          child: Padding(
                            padding: EdgeInsets.all(cardPad),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                const Text(
                                  '1. Datos del Cliente y Vehículo',
                                  style: TextStyle(
                                    fontSize: 15.5,
                                    fontWeight: FontWeight.w800,
                                    color: AutolavadoColors.inkDark,
                                  ),
                                ),
                                SizedBox(height: esEscritorio ? 8 : 14),
                                if (esMovilEstrecho) ...[
                                  TextFormField(
                                    controller: _nombreController,
                                    decoration: const InputDecoration(
                                      labelText: 'Nombre del cliente',
                                      prefixIcon: Icon(Icons.person_outline),
                                    ),
                                    validator: (val) => (val == null || val.trim().isEmpty)
                                        ? 'Ingresa el nombre del cliente'
                                        : null,
                                  ),
                                  const SizedBox(height: 12),
                                  TextFormField(
                                    controller: _placasController,
                                    textCapitalization: TextCapitalization.characters,
                                    decoration: const InputDecoration(
                                      labelText: 'Placas',
                                      prefixIcon: Icon(Icons.pin_outlined),
                                    ),
                                    validator: (val) => (val == null || val.trim().isEmpty)
                                        ? 'Ingresa las placas'
                                        : null,
                                  ),
                                ] else
                                  Row(
                                    children: [
                                      Expanded(
                                        flex: 3,
                                        child: TextFormField(
                                          controller: _nombreController,
                                          decoration: const InputDecoration(
                                            labelText: 'Nombre del cliente',
                                            prefixIcon: Icon(Icons.person_outline),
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
                                          ),
                                          validator: (val) => (val == null || val.trim().isEmpty)
                                              ? 'Ingresa las placas'
                                              : null,
                                        ),
                                      ),
                                    ],
                                  ),
                              ],
                            ),
                          ),
                        ),
                        SizedBox(height: gapSection),

                        // Tarjeta 2: Variables de evaluación ML + Strategy
                        Card(
                          child: Padding(
                            padding: EdgeInsets.all(cardPad),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                const Text(
                                  '2. Tamaño del Vehículo (tamano_vehiculo: 1 a 4)',
                                  style: TextStyle(
                                    fontSize: 15.5,
                                    fontWeight: FontWeight.w800,
                                    color: AutolavadoColors.inkDark,
                                  ),
                                ),
                                SizedBox(height: esEscritorio ? 6 : 10),
                                SingleChildScrollView(
                                  scrollDirection: Axis.horizontal,
                                  child: SegmentedButton<int>(
                                    showSelectedIcon: false,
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
                                ),
                                SizedBox(height: esEscritorio ? 10 : 18),

                                // Nivel de suciedad (1 a 5)
                                Wrap(
                                  alignment: WrapAlignment.spaceBetween,
                                  crossAxisAlignment: WrapCrossAlignment.center,
                                  spacing: 8,
                                  runSpacing: 6,
                                  children: [
                                    const Text(
                                      '3. Nivel de Suciedad (1 a 5)',
                                      style: TextStyle(
                                        fontSize: 15.5,
                                        fontWeight: FontWeight.w800,
                                        color: AutolavadoColors.inkDark,
                                      ),
                                    ),
                                    Chip(
                                      visualDensity: esEscritorio ? VisualDensity.compact : VisualDensity.standard,
                                      backgroundColor: AutolavadoColors.brandLavenderSoft,
                                      label: Text(
                                        _etiquetaSuciedad(_nivelSuciedad),
                                        style: const TextStyle(
                                          fontWeight: FontWeight.bold,
                                          color: AutolavadoColors.brandIndigo,
                                        ),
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
                                SizedBox(height: esEscritorio ? 6 : 12),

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
                                SizedBox(height: esEscritorio ? 10 : 16),

                                // Switch de presencia de pelo de mascota
                                Material(
                                  color: AutolavadoColors.canvasBg,
                                  clipBehavior: Clip.antiAlias,
                                  shape: RoundedRectangleBorder(
                                    borderRadius: BorderRadius.circular(14),
                                    side: const BorderSide(color: AutolavadoColors.brandBorder),
                                  ),
                                  child: SwitchListTile(
                                    dense: esEscritorio,
                                    title: const Text(
                                      'Presencia de pelo de mascota en asientos/alfombras',
                                      style: TextStyle(fontWeight: FontWeight.w600),
                                    ),
                                    subtitle: const Text(
                                      'Activa ReglaPeloMascotaStrategy si tiempo >= 60 min y el modelo predice express/básico',
                                      style: TextStyle(fontSize: 12),
                                    ),
                                    secondary: const Icon(
                                      Icons.pets_rounded,
                                      color: AutolavadoColors.foamMagenta,
                                    ),
                                    value: _tienePeloMascota,
                                    onChanged: (val) {
                                      setState(() {
                                        _tienePeloMascota = val;
                                      });
                                    },
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                        SizedBox(height: esEscritorio ? 12 : 18),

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
                          height: esEscritorio ? 48 : 54,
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
                                  ? 'Evaluando en servidor (.joblib + Reglas)...'
                                  : 'Obtener Recomendación y Registrar Orden',
                              style: const TextStyle(
                                fontSize: 15.5,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }
}
