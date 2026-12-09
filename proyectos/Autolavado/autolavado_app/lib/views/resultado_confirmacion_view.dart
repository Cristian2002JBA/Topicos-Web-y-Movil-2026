import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../models/orden_lavado.dart';
import '../theme/autolavado_theme.dart';

/// Pantalla / Widget de Resultado y Confirmación de Orden.
class ResultadoConfirmacionView extends StatelessWidget {
  final OrdenLavado orden;
  final bool esPantallaCompleta;

  const ResultadoConfirmacionView({
    super.key,
    required this.orden,
    this.esPantallaCompleta = true,
  });

  @override
  Widget build(BuildContext context) {
    final contenido = SingleChildScrollView(
      padding: const EdgeInsets.all(16.0),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 880),
          child: TarjetaDetalleOrdenWidget(orden: orden),
        ),
      ),
    );

    if (!esPantallaCompleta) {
      return contenido;
    }

    return Scaffold(
      appBar: AppBar(
        title: Text(
          'Orden Confirmada • ${orden.folio}',
          style: const TextStyle(
            fontWeight: FontWeight.w800,
            color: AutolavadoColors.brandIndigo,
          ),
        ),
        bottom: const PreferredSize(
          preferredSize: Size.fromHeight(1),
          child: Divider(height: 1, thickness: 1, color: AutolavadoColors.brandBorder),
        ),
      ),
      body: contenido,
    );
  }
}

/// Widget reutilizable tanto en la pantalla de confirmación pos-recomendación
/// como en la pestaña de consulta por folio.
class TarjetaDetalleOrdenWidget extends StatelessWidget {
  final OrdenLavado orden;

  const TarjetaDetalleOrdenWidget({super.key, required this.orden});

  @override
  Widget build(BuildContext context) {
    final rec = orden.recomendacion;
    final paq = orden.paqueteDetalle;
    final ent = orden.entradas;
    final corregido = rec.corregidoPorReglas;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Encabezado estilo Car Wash con degradado índigo-púrpura y Folio único
        Container(
          padding: const EdgeInsets.all(20.0),
          decoration: BoxDecoration(
            gradient: const LinearGradient(
              colors: [
                AutolavadoColors.brandIndigo,
                AutolavadoColors.foamDeepPurple,
              ],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
            borderRadius: BorderRadius.circular(22),
            boxShadow: [
              BoxShadow(
                color: AutolavadoColors.brandIndigo.withValues(alpha: 0.22),
                blurRadius: 16,
                offset: const Offset(0, 6),
              ),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.16),
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: const Icon(
                      Icons.receipt_long_rounded,
                      size: 26,
                      color: Colors.white,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'FOLIO DE ORDEN REGISTRADA',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.2,
                            color: Colors.white.withValues(alpha: 0.85),
                          ),
                        ),
                        SelectableText(
                          orden.folio,
                          style: const TextStyle(
                            fontSize: 25,
                            fontWeight: FontWeight.w900,
                            color: Colors.white,
                          ),
                        ),
                      ],
                    ),
                  ),
                  IconButton.filledTonal(
                    tooltip: 'Copiar folio',
                    style: IconButton.styleFrom(
                      backgroundColor: Colors.white.withValues(alpha: 0.18),
                      foregroundColor: Colors.white,
                    ),
                    onPressed: () {
                      Clipboard.setData(ClipboardData(text: orden.folio));
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(content: Text('Folio ${orden.folio} copiado al portapapeles')),
                      );
                    },
                    icon: const Icon(Icons.copy_rounded),
                  ),
                ],
              ),
              Divider(
                height: 24,
                color: Colors.white.withValues(alpha: 0.25),
              ),
              Wrap(
                spacing: 18,
                runSpacing: 8,
                children: [
                  _InfoChip(icon: Icons.person, label: 'Cliente', value: orden.nombreCliente),
                  _InfoChip(icon: Icons.pin_outlined, label: 'Placas', value: orden.placas),
                  if (orden.creadoEn.isNotEmpty)
                    _InfoChip(
                      icon: Icons.calendar_today,
                      label: 'Registrado',
                      value: orden.creadoEn,
                    ),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),

        // Paquete Final Recomendado + Confianza del Modelo
        Card(
          child: Padding(
            padding: const EdgeInsets.all(18.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: AutolavadoColors.brandLavenderSoft,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: const Text(
                        'PAQUETE FINAL RECOMENDADO',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w800,
                          color: AutolavadoColors.brandIndigo,
                        ),
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: AutolavadoColors.canvasBg,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: AutolavadoColors.brandLavender),
                      ),
                      child: Text(
                        'Confianza ML: ${rec.confianzaPorcentaje.toStringAsFixed(1)}%',
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.bold,
                          color: AutolavadoColors.brandIndigoDark,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  paq.nombre.isNotEmpty ? paq.nombre : rec.claseRecomendada,
                  style: const TextStyle(
                    fontSize: 21,
                    fontWeight: FontWeight.w800,
                    color: AutolavadoColors.inkDark,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  'Código de catálogo: ${rec.claseRecomendada}',
                  style: const TextStyle(
                    color: AutolavadoColors.inkMuted,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  paq.descripcion,
                  style: const TextStyle(color: AutolavadoColors.inkDark, height: 1.4),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: Container(
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: AutolavadoColors.successGreen.withValues(alpha: 0.08),
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(
                            color: AutolavadoColors.successGreen.withValues(alpha: 0.25),
                          ),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text(
                              'Precio Total',
                              style: TextStyle(fontSize: 12, color: AutolavadoColors.inkMuted),
                            ),
                            Text(
                              '\$${paq.precio.toStringAsFixed(2)} MXN',
                              style: const TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.bold,
                                color: AutolavadoColors.successGreen,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Container(
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: AutolavadoColors.brandLavenderSoft,
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(color: AutolavadoColors.brandBorder),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text(
                              'Duración del Paquete',
                              style: TextStyle(fontSize: 12, color: AutolavadoColors.inkMuted),
                            ),
                            Text(
                              '${paq.duracionMinutos} minutos',
                              style: const TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.bold,
                                color: AutolavadoColors.brandIndigo,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),

        // Badge / Alerta visual de Reglas de Negocio (Strategy)
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: corregido ? const Color(0xFFFFF8E6) : const Color(0xFFECFDF5),
            borderRadius: BorderRadius.circular(18),
            border: Border.all(
              color: corregido ? const Color(0xFFF59E0B) : AutolavadoColors.successGreen,
              width: 1.4,
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(
                    corregido ? Icons.rule_rounded : Icons.verified_rounded,
                    color: corregido ? Colors.amber.shade900 : AutolavadoColors.successGreen,
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      corregido
                          ? 'DECISIÓN CORREGIDA POR REGLA DE NEGOCIO (PATRÓN STRATEGY)'
                          : 'DECISIÓN DIRECTA DEL MODELO ML (SIN CORRECCIÓN POR REGLAS)',
                      style: TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 13,
                        color: corregido
                            ? Colors.amber.shade900
                            : AutolavadoColors.successGreen,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              if (corregido) ...[
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Chip(
                      backgroundColor: Colors.white,
                      label: Text(
                        'Predicción ML: ${rec.prediccionOriginalModelo}',
                        style: const TextStyle(decoration: TextDecoration.lineThrough),
                      ),
                    ),
                    const Icon(Icons.arrow_forward_rounded, size: 20),
                    Chip(
                      backgroundColor: Colors.amber.shade200,
                      label: Text(
                        'Recomendación Final: ${rec.claseRecomendada}',
                        style: const TextStyle(fontWeight: FontWeight.bold),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
              ],
              Text(
                rec.explicacionRegla,
                style: const TextStyle(
                  fontSize: 14,
                  height: 1.45,
                  color: AutolavadoColors.inkDark,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),

        // Ranking de alternativas (predict_proba)
        Card(
          child: Padding(
            padding: const EdgeInsets.all(18.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Ranking de Probabilidades del Modelo (.joblib)',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w800,
                    color: AutolavadoColors.inkDark,
                  ),
                ),
                const SizedBox(height: 4),
                const Text(
                  'Distribución completa calculada por RandomForestClassifier (predict_proba):',
                  style: TextStyle(fontSize: 12, color: AutolavadoColors.inkMuted),
                ),
                const SizedBox(height: 14),
                ...rec.rankingAlternativas.map((alt) {
                  final esElegidaFinal = alt.paquete == rec.claseRecomendada;
                  final esPredichaML = alt.paquete == rec.prediccionOriginalModelo;
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 12.0),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                alt.paquete,
                                style: TextStyle(
                                  color: AutolavadoColors.inkDark,
                                  fontWeight: (esElegidaFinal || esPredichaML)
                                      ? FontWeight.bold
                                      : FontWeight.normal,
                                ),
                              ),
                            ),
                            if (esElegidaFinal)
                              Container(
                                margin: const EdgeInsets.only(right: 6),
                                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                decoration: BoxDecoration(
                                  color: AutolavadoColors.successGreen.withValues(alpha: 0.14),
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: const Text(
                                  'Final',
                                  style: TextStyle(
                                    fontSize: 10.5,
                                    fontWeight: FontWeight.bold,
                                    color: AutolavadoColors.successGreen,
                                  ),
                                ),
                              ),
                            if (esPredichaML && corregido)
                              Container(
                                margin: const EdgeInsets.only(right: 6),
                                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                decoration: BoxDecoration(
                                  color: AutolavadoColors.brandLavenderSoft,
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: const Text(
                                  'Top ML',
                                  style: TextStyle(
                                    fontSize: 10.5,
                                    fontWeight: FontWeight.bold,
                                    color: AutolavadoColors.brandIndigo,
                                  ),
                                ),
                              ),
                            Text(
                              '${alt.porcentaje.toStringAsFixed(2)}%',
                              style: const TextStyle(fontWeight: FontWeight.bold),
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        ClipRRect(
                          borderRadius: BorderRadius.circular(8),
                          child: LinearProgressIndicator(
                            value: alt.probabilidad.clamp(0.0, 1.0),
                            minHeight: 10,
                            backgroundColor: AutolavadoColors.brandLavenderSoft,
                            valueColor: AlwaysStoppedAnimation<Color>(
                              esElegidaFinal
                                  ? AutolavadoColors.brandIndigo
                                  : AutolavadoColors.brandLavender,
                            ),
                          ),
                        ),
                      ],
                    ),
                  );
                }),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),

        // Resumen de Entradas Evaluadas
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Parámetros del Vehículo Evaluados',
                  style: TextStyle(
                    fontWeight: FontWeight.w800,
                    fontSize: 15,
                    color: AutolavadoColors.inkDark,
                  ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    Chip(label: Text('Vehículo: ${ent.etiquetaTamano}')),
                    Chip(label: Text('Suciedad: Nivel ${ent.nivelSuciedad}/5')),
                    Chip(label: Text('Días sin lavar: ${ent.diasSinLavar}')),
                    Chip(
                      label: Text(
                        'Pelo de mascota: ${ent.tienePeloMascota ? "Sí" : "No"}',
                      ),
                    ),
                    Chip(label: Text('Tiempo disponible: ${ent.tiempoDisponibleMin} min')),
                  ],
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _InfoChip extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;

  const _InfoChip({
    required this.icon,
    required this.label,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 16, color: Colors.white.withValues(alpha: 0.85)),
        const SizedBox(width: 5),
        Text(
          '$label: ',
          style: TextStyle(fontSize: 12, color: Colors.white.withValues(alpha: 0.82)),
        ),
        Text(
          value,
          style: const TextStyle(
            fontWeight: FontWeight.bold,
            fontSize: 13,
            color: Colors.white,
          ),
        ),
      ],
    );
  }
}
