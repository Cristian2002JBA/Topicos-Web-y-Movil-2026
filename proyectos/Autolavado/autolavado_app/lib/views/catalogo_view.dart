import 'package:flutter/material.dart';
import '../controllers/autolavado_controller.dart';
import '../models/paquete_servicio.dart';
import '../theme/autolavado_theme.dart';
import '../widgets/foam_hero_banner.dart';

/// Vista de Catálogo de Paquetes:
/// - Banner hero estilo Car Wash con espuma magenta y acceso al recomendador.
/// - Barra de búsqueda (?q=) conectada al backend GET /api/catalogo/?q=
/// - Diseño responsivo (2 columnas en web/tablet, 1 columna en móvil).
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

  Color _colorPorCodigo(String codigo) {
    switch (codigo) {
      case 'express':
        return const Color(0xFF0F766E);
      case 'basico':
        return AutolavadoColors.brandIndigo;
      case 'detallado_interior':
        return AutolavadoColors.foamMagenta;
      case 'premium_completo':
        return const Color(0xFF9333EA);
      default:
        return AutolavadoColors.brandIndigo;
    }
  }

  void _mostrarDetallePaquete(PaqueteServicio paquete) {
    final color = _colorPorCodigo(paquete.codigo);
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 16, 24, 24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Center(
                  child: Container(
                    width: 48,
                    height: 5,
                    decoration: BoxDecoration(
                      color: AutolavadoColors.brandBorder,
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                ),
                const SizedBox(height: 18),
                Row(
                  children: [
                    Container(
                      width: 52,
                      height: 52,
                      decoration: BoxDecoration(
                        color: color.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(16),
                      ),
                      child: Icon(_iconoPorCodigo(paquete.codigo), color: color, size: 28),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            paquete.nombre,
                            style: Theme.of(context).textTheme.titleLarge?.copyWith(
                                  fontWeight: FontWeight.w800,
                                  color: AutolavadoColors.inkDark,
                                ),
                          ),
                          const SizedBox(height: 4),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                            decoration: BoxDecoration(
                              color: color.withValues(alpha: 0.10),
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Text(
                              'Código: ${paquete.codigo}',
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w700,
                                color: color,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 18),
                const Text(
                  'Descripción del servicio',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: AutolavadoColors.inkMuted,
                    fontSize: 13,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  paquete.descripcion,
                  style: const TextStyle(
                    fontSize: 15,
                    height: 1.45,
                    color: AutolavadoColors.inkDark,
                  ),
                ),
                const SizedBox(height: 18),
                Row(
                  children: [
                    Expanded(
                      child: _MetricTile(
                        icon: Icons.attach_money_rounded,
                        label: 'Precio',
                        value: '\$${paquete.precio.toStringAsFixed(2)} MXN',
                        color: AutolavadoColors.successGreen,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _MetricTile(
                        icon: Icons.timer_outlined,
                        label: 'Duración estimada',
                        value: '${paquete.duracionMinutos} minutos',
                        color: AutolavadoColors.brandIndigo,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                const Text(
                  '¿Qué incluye este paquete?',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: AutolavadoColors.inkMuted,
                    fontSize: 13,
                  ),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    const Chip(
                      avatar: Icon(Icons.check_circle, color: AutolavadoColors.brandIndigo, size: 18),
                      label: Text('Lavado Exterior con Espuma Activa'),
                    ),
                    Chip(
                      avatar: Icon(
                        paquete.incluyeInterior ? Icons.check_circle : Icons.cancel,
                        color: paquete.incluyeInterior
                            ? AutolavadoColors.successGreen
                            : Colors.grey,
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
                        color: paquete.incluyeEncerado
                            ? AutolavadoColors.foamMagenta
                            : Colors.grey,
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
                const SizedBox(height: 22),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    onPressed: () {
                      Navigator.pop(ctx);
                      widget.onIrARecomendar();
                    },
                    icon: const Icon(Icons.auto_awesome_rounded),
                    label: const Text('Evaluar mi vehículo con el Recomendador'),
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _construirTarjetaPaquete(PaqueteServicio p) {
    final color = _colorPorCodigo(p.codigo);
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => _mostrarDetallePaquete(p),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Container(
              height: 4,
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: [color, color.withValues(alpha: 0.45)],
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(16.0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        width: 44,
                        height: 44,
                        decoration: BoxDecoration(
                          color: color.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(13),
                        ),
                        child: Icon(_iconoPorCodigo(p.codigo), color: color, size: 22),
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
                                fontWeight: FontWeight.w800,
                                color: AutolavadoColors.inkDark,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              'Código: ${p.codigo}',
                              style: const TextStyle(
                                fontSize: 12,
                                color: AutolavadoColors.inkMuted,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                        decoration: BoxDecoration(
                          color: AutolavadoColors.brandLavenderSoft,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: AutolavadoColors.brandLavender),
                        ),
                        child: Text(
                          '\$${p.precio.toStringAsFixed(2)}',
                          style: const TextStyle(
                            fontWeight: FontWeight.w800,
                            fontSize: 15,
                            color: AutolavadoColors.brandIndigo,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Text(
                    p.descripcion,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: AutolavadoColors.inkMuted,
                      fontSize: 13.5,
                      height: 1.4,
                    ),
                  ),
                  const SizedBox(height: 14),
                  Wrap(
                    spacing: 8,
                    runSpacing: 6,
                    children: [
                      _SmallBadge(
                        icon: Icons.schedule_rounded,
                        text: '${p.duracionMinutos} min',
                        color: AutolavadoColors.brandIndigo,
                      ),
                      _SmallBadge(
                        icon: p.incluyeInterior
                            ? Icons.airline_seat_recline_extra_rounded
                            : Icons.block_rounded,
                        text: p.incluyeInterior ? 'Con Interior' : 'Sin Interior',
                        color: p.incluyeInterior
                            ? AutolavadoColors.successGreen
                            : AutolavadoColors.inkMuted,
                      ),
                      _SmallBadge(
                        icon: p.incluyeEncerado
                            ? Icons.auto_fix_high_rounded
                            : Icons.block_rounded,
                        text: p.incluyeEncerado ? 'Con Encerado' : 'Sin Encerado',
                        color: p.incluyeEncerado
                            ? AutolavadoColors.foamMagenta
                            : AutolavadoColors.inkMuted,
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  List<Widget> _construirListaOGridPaquetes(
    List<PaqueteServicio> paquetes,
    bool dosColumnas,
  ) {
    if (!dosColumnas) {
      return [
        for (var i = 0; i < paquetes.length; i++) ...[
          _construirTarjetaPaquete(paquetes[i]),
          if (i < paquetes.length - 1) const SizedBox(height: 12),
        ],
      ];
    }

    final filas = <Widget>[];
    for (var i = 0; i < paquetes.length; i += 2) {
      final izquierdo = _construirTarjetaPaquete(paquetes[i]);
      final derecho = (i + 1 < paquetes.length)
          ? _construirTarjetaPaquete(paquetes[i + 1])
          : const SizedBox.shrink();

      filas.add(
        IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(child: izquierdo),
              const SizedBox(width: 14),
              Expanded(child: derecho),
            ],
          ),
        ),
      );
      if (i + 2 < paquetes.length) {
        filas.add(const SizedBox(height: 14));
      }
    }
    return filas;
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) {
        final ctrl = widget.controller;
        return LayoutBuilder(
          builder: (context, constraints) {
            final esAmplio = constraints.maxWidth >= 760;
            final padH = esAmplio ? 24.0 : 16.0;

            return RefreshIndicator(
              onRefresh: () => ctrl.cargarCatalogo(query: _searchController.text),
              child: ListView(
                padding: EdgeInsets.fromLTRB(padH, 16, padH, 24),
                children: [
                  Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 1100),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          FoamHeroBanner(
                            onEvaluar: widget.onIrARecomendar,
                            compact: !esAmplio,
                          ),
                          const SizedBox(height: 16),

                          // Barra de búsqueda conectada a ?q=
                          Container(
                            padding: const EdgeInsets.all(10),
                            decoration: BoxDecoration(
                              color: Colors.white,
                              borderRadius: BorderRadius.circular(18),
                              border: Border.all(color: AutolavadoColors.brandBorder),
                            ),
                            child: Row(
                              children: [
                                Expanded(
                                  child: TextField(
                                    controller: _searchController,
                                    onSubmitted: (_) => _ejecutarBusqueda(),
                                    decoration: InputDecoration(
                                      hintText:
                                          'Buscar paquete (ej. express, interior, encerado)...',
                                      prefixIcon: const Icon(
                                        Icons.search_rounded,
                                        color: AutolavadoColors.brandIndigo,
                                      ),
                                      suffixIcon: _searchController.text.isNotEmpty
                                          ? IconButton(
                                              icon: const Icon(Icons.clear_rounded),
                                              onPressed: () {
                                                _searchController.clear();
                                                _ejecutarBusqueda();
                                                setState(() {});
                                              },
                                            )
                                          : null,
                                      border: InputBorder.none,
                                      enabledBorder: InputBorder.none,
                                      focusedBorder: InputBorder.none,
                                      isDense: true,
                                      contentPadding: const EdgeInsets.symmetric(
                                        horizontal: 8,
                                        vertical: 10,
                                      ),
                                    ),
                                    onChanged: (_) => setState(() {}),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                FilledButton.icon(
                                  onPressed: _ejecutarBusqueda,
                                  icon: const Icon(Icons.filter_list_rounded, size: 18),
                                  label: const Text('Buscar'),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(height: 18),

                          if (ctrl.cargandoCatalogo)
                            const Padding(
                              padding: EdgeInsets.symmetric(vertical: 48.0),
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
                            Card(
                              color: Colors.red.shade50,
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
                            )
                          else if (ctrl.paquetes.isEmpty)
                            const Card(
                              child: Padding(
                                padding: EdgeInsets.all(28.0),
                                child: Center(
                                  child: Text(
                                    'No se encontraron paquetes para la búsqueda actual.',
                                  ),
                                ),
                              ),
                            )
                          else ...[
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                const Text(
                                  'SERVICIOS & PAQUETES VIGENTES',
                                  style: TextStyle(
                                    fontSize: 12,
                                    fontWeight: FontWeight.w800,
                                    letterSpacing: 1.1,
                                    color: AutolavadoColors.brandIndigo,
                                  ),
                                ),
                                Text(
                                  '${ctrl.paquetes.length} paquete(s)',
                                  style: const TextStyle(
                                    fontSize: 12.5,
                                    fontWeight: FontWeight.w600,
                                    color: AutolavadoColors.inkMuted,
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 10),
                            ..._construirListaOGridPaquetes(ctrl.paquetes, esAmplio),
                          ],
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            );
          },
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
        color: color.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: color.withValues(alpha: 0.25)),
      ),
      child: Row(
        children: [
          Icon(icon, color: color),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: const TextStyle(fontSize: 11, color: AutolavadoColors.inkMuted)),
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
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.09),
        borderRadius: BorderRadius.circular(9),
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
