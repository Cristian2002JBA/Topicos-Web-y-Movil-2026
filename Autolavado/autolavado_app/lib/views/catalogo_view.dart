import 'package:flutter/material.dart';
import '../controllers/autolavado_controller.dart';
import '../models/paquete_servicio.dart';

/// Vista de Catálogo de Paquetes:
/// - Barra de búsqueda (?q=) conectada al backend GET /api/catalogo/?q=
/// - Manejo explícito de carga (CircularProgressIndicator) y errores de red.
/// - Vista de detalle emergente/pantalla al tocar cualquier paquete.
class CatalogoView extends StatefulWidget {
  final AutolavadoController controller;
  final VoidCallback onIrARecomendar;

  const CatalogoView({
    super.key,
    required this.controller,
    required this.onIrARecomendar,
  });

  @override
  State<CatalogoView> createState() => _CatalogoViewState();
}

class _CatalogoViewState extends State<CatalogoView> {
  final TextEditingController _searchController = TextEditingController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.controller.cargarCatalogo();
    });
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  void _ejecutarBusqueda() {
    widget.controller.cargarCatalogo(query: _searchController.text);
  }

  IconData _iconoPorCodigo(String codigo) {
    switch (codigo) {
      case 'express':
        return Icons.flash_on_rounded;
      case 'basico':
        return Icons.local_car_wash_rounded;
      case 'detallado_interior':
        return Icons.cleaning_services_rounded;
      case 'premium_completo':
        return Icons.workspace_premium_rounded;
      default:
        return Icons.directions_car_filled_rounded;
    }
  }

  Color _colorPorCodigo(String codigo, BuildContext context) {
    switch (codigo) {
      case 'express':
        return Colors.teal.shade700;
      case 'basico':
        return Colors.blue.shade700;
      case 'detallado_interior':
        return Colors.deepPurple.shade700;
      case 'premium_completo':
        return Colors.amber.shade900;
      default:
        return Theme.of(context).colorScheme.primary;
    }
  }

  void _mostrarDetallePaquete(PaqueteServicio paquete) {
    final color = _colorPorCodigo(paquete.codigo, context);
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return Padding(
          padding: const EdgeInsets.fromLTRB(24, 20, 24, 28),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 48,
                  height: 5,
                  decoration: BoxDecoration(
                    color: Colors.grey.shade300,
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Row(
                children: [
                  CircleAvatar(
                    radius: 26,
                    backgroundColor: color.withOpacity(0.15),
                    child: Icon(_iconoPorCodigo(paquete.codigo), color: color, size: 28),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          paquete.nombre,
                          style: Theme.of(context).textTheme.titleLarge?.copyWith(
                                fontWeight: FontWeight.bold,
                              ),
                        ),
                        const SizedBox(height: 4),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                          decoration: BoxDecoration(
                            color: color.withOpacity(0.12),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Text(
                            'Código: ${paquete.codigo}',
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w600,
                              color: color,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 20),
              Text(
                'Descripción del servicio',
                style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.bold,
                      color: Colors.grey.shade700,
                    ),
              ),
              const SizedBox(height: 6),
              Text(
                paquete.descripcion,
                style: const TextStyle(fontSize: 15, height: 1.4),
              ),
              const SizedBox(height: 20),
              Row(
                children: [
                  Expanded(
                    child: _MetricTile(
                      icon: Icons.attach_money_rounded,
                      label: 'Precio',
                      value: '\$${paquete.precio.toStringAsFixed(2)} MXN',
                      color: Colors.green.shade700,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: _MetricTile(
                      icon: Icons.timer_outlined,
                      label: 'Duración estimada',
                      value: '${paquete.duracionMinutos} minutos',
                      color: Colors.indigo.shade700,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              Text(
                '¿Qué incluye este paquete?',
                style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.bold,
                      color: Colors.grey.shade700,
                    ),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 10,
                runSpacing: 8,
                children: [
                  const Chip(
                    avatar: Icon(Icons.check_circle, color: Colors.teal, size: 18),
                    label: Text('Lavado Exterior con Espuma Activa'),
                  ),
                  Chip(
                    avatar: Icon(
                      paquete.incluyeInterior ? Icons.check_circle : Icons.cancel,
                      color: paquete.incluyeInterior ? Colors.green : Colors.grey,
                      size: 18,
                    ),
                    label: Text(
                      paquete.incluyeInterior
                          ? 'Incluye Limpieza Interior'
                          : 'Sin Limpieza Interior',
                    ),
                  ),
                  Chip(
                    avatar: Icon(
                      paquete.incluyeEncerado ? Icons.check_circle : Icons.cancel,
                      color: paquete.incluyeEncerado ? Colors.amber.shade800 : Colors.grey,
                      size: 18,
                    ),
                    label: Text(
                      paquete.incluyeEncerado
                          ? 'Incluye Encerado y Chasis'
                          : 'Sin Encerado',
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 24),
              SizedBox(
                width: double.infinity,
                child: FilledButton.icon(
                  onPressed: () {
                    Navigator.pop(ctx);
                    widget.onIrARecomendar();
                  },
                  icon: const Icon(Icons.auto_awesome),
                  label: const Text('Evaluar mi vehículo con el Recomendador'),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) {
        final ctrl = widget.controller;
        return Padding(
          padding: const EdgeInsets.all(16.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Barra de búsqueda conectada a ?q=
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _searchController,
                      onSubmitted: (_) => _ejecutarBusqueda(),
                      decoration: InputDecoration(
                        hintText: 'Buscar paquete (ej. express, interior, encerado)...',
                        prefixIcon: const Icon(Icons.search),
                        suffixIcon: _searchController.text.isNotEmpty
                            ? IconButton(
                                icon: const Icon(Icons.clear),
                                onPressed: () {
                                  _searchController.clear();
                                  _ejecutarBusqueda();
                                  setState(() {});
                                },
                              )
                            : null,
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(14),
                        ),
                        isDense: true,
                      ),
                      onChanged: (_) => setState(() {}),
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.tonalIcon(
                    onPressed: _ejecutarBusqueda,
                    icon: const Icon(Icons.filter_list),
                    label: const Text('Buscar'),
                  ),
                ],
              ),
              const SizedBox(height: 16),

              if (ctrl.cargandoCatalogo)
                const Expanded(
                  child: Center(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        CircularProgressIndicator(),
                        SizedBox(height: 12),
                        Text('Cargando catálogo desde Django REST API...'),
                      ],
                    ),
                  ),
                )
              else if (ctrl.errorCatalogo != null)
                Expanded(
                  child: Center(
                    child: Card(
                      color: Colors.red.shade50,
                      margin: const EdgeInsets.symmetric(horizontal: 16),
                      child: Padding(
                        padding: const EdgeInsets.all(20.0),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(Icons.cloud_off, size: 48, color: Colors.red.shade700),
                            const SizedBox(height: 12),
                            Text(
                              'Error al cargar el catálogo',
                              style: TextStyle(
                                fontSize: 17,
                                fontWeight: FontWeight.bold,
                                color: Colors.red.shade900,
                              ),
                            ),
                            const SizedBox(height: 8),
                            Text(
                              ctrl.errorCatalogo!,
                              textAlign: TextAlign.center,
                              style: TextStyle(color: Colors.red.shade800),
                            ),
                            const SizedBox(height: 16),
                            FilledButton.icon(
                              onPressed: _ejecutarBusqueda,
                              icon: const Icon(Icons.refresh),
                              label: const Text('Reintentar conexión'),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                )
              else if (ctrl.paquetes.isEmpty)
                const Expanded(
                  child: Center(
                    child: Text('No se encontraron paquetes para la búsqueda actual.'),
                  ),
                )
              else
                Expanded(
                  child: RefreshIndicator(
                    onRefresh: () => ctrl.cargarCatalogo(query: _searchController.text),
                    child: ListView.separated(
                      itemCount: ctrl.paquetes.length,
                      separatorBuilder: (_, __) => const SizedBox(height: 12),
                      itemBuilder: (context, index) {
                        final p = ctrl.paquetes[index];
                        final color = _colorPorCodigo(p.codigo, context);
                        return Card(
                          elevation: 2,
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: InkWell(
                            borderRadius: BorderRadius.circular(16),
                            onTap: () => _mostrarDetallePaquete(p),
                            child: Padding(
                              padding: const EdgeInsets.all(16.0),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    children: [
                                      CircleAvatar(
                                        backgroundColor: color.withOpacity(0.14),
                                        child: Icon(_iconoPorCodigo(p.codigo), color: color),
                                      ),
                                      const SizedBox(width: 12),
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          children: [
                                            Text(
                                              p.nombre,
                                              style: const TextStyle(
                                                fontSize: 16,
                                                fontWeight: FontWeight.bold,
                                              ),
                                            ),
                                            Text(
                                              'Código: ${p.codigo}',
                                              style: TextStyle(
                                                fontSize: 12,
                                                color: Colors.grey.shade600,
                                              ),
                                            ),
                                          ],
                                        ),
                                      ),
                                      Container(
                                        padding: const EdgeInsets.symmetric(
                                          horizontal: 12,
                                          vertical: 6,
                                        ),
                                        decoration: BoxDecoration(
                                          color: Colors.green.shade50,
                                          borderRadius: BorderRadius.circular(12),
                                          border: Border.all(color: Colors.green.shade300),
                                        ),
                                        child: Text(
                                          '\$${p.precio.toStringAsFixed(2)}',
                                          style: TextStyle(
                                            fontWeight: FontWeight.bold,
                                            fontSize: 15,
                                            color: Colors.green.shade800,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 10),
                                  Text(
                                    p.descripcion,
                                    maxLines: 2,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(color: Colors.grey.shade800),
                                  ),
                                  const SizedBox(height: 12),
                                  Wrap(
                                    spacing: 8,
                                    runSpacing: 6,
                                    children: [
                                      _SmallBadge(
                                        icon: Icons.schedule,
                                        text: '${p.duracionMinutos} min',
                                        color: Colors.indigo,
                                      ),
                                      _SmallBadge(
                                        icon: p.incluyeInterior
                                            ? Icons.airline_seat_recline_extra
                                            : Icons.block,
                                        text: p.incluyeInterior ? 'Con Interior' : 'Sin Interior',
                                        color: p.incluyeInterior ? Colors.teal : Colors.grey,
                                      ),
                                      _SmallBadge(
                                        icon: p.incluyeEncerado
                                            ? Icons.auto_fix_high
                                            : Icons.block,
                                        text: p.incluyeEncerado ? 'Con Encerado' : 'Sin Encerado',
                                        color: p.incluyeEncerado
                                            ? Colors.amber.shade800
                                            : Colors.grey,
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          ),
                        );
                      },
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

class _MetricTile extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final Color color;

  const _MetricTile({
    required this.icon,
    required this.label,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: color.withOpacity(0.08),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withOpacity(0.25)),
      ),
      child: Row(
        children: [
          Icon(icon, color: color),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: TextStyle(fontSize: 11, color: Colors.grey.shade700)),
                Text(
                  value,
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 14,
                    color: color,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _SmallBadge extends StatelessWidget {
  final IconData icon;
  final String text;
  final Color color;

  const _SmallBadge({
    required this.icon,
    required this.text,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: color),
          const SizedBox(width: 4),
          Text(
            text,
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: color,
            ),
          ),
        ],
      ),
    );
  }
}

