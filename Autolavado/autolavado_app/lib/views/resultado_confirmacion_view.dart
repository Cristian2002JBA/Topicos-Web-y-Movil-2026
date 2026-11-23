import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../models/orden_lavado.dart';

/// Pantalla / Widget de Resultado y Confirmación de Orden.
/// Muestra claramente:
/// 1. El Folio generado (ej. LAV-8F3A12).
/// 2. El paquete final recomendado y su precio/duración.
/// 3. El porcentaje de confianza del modelo (confianza * 100).
/// 4. Un badge/alerta visual que indica si las reglas Strategy corrigieron al modelo
///    (corregido_por_reglas), mostrando prediccion_original_modelo vs clase_recomendada
///    y la explicacion_regla.
/// 5. El ranking de alternativas con barras de progreso y porcentajes de cada clase.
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
      child: TarjetaDetalleOrdenWidget(orden: orden),
    );

    if (!esPantallaCompleta) {
      return contenido;
    }

    return Scaffold(
      appBar: AppBar(
        title: Text('Orden Confirmada • ${orden.folio}'),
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
        // Encabezado con Folio único y datos del cliente
        Card(
          elevation: 3,
          color: Theme.of(context).colorScheme.primaryContainer,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
          child: Padding(
            padding: const EdgeInsets.all(18.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.receipt_long_rounded, size: 28),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'FOLIO DE ORDEN REGISTRADA',
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.w700,
                              letterSpacing: 1.1,
                            ),
                          ),
                          SelectableText(
                            orden.folio,
                            style: const TextStyle(
                              fontSize: 24,
                              fontWeight: FontWeight.w900,
                            ),
                          ),
                        ],
                      ),
                    ),
                    IconButton.filledTonal(
                      tooltip: 'Copiar folio',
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
                const Divider(height: 20),
                Wrap(
                  spacing: 16,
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
        ),
        const SizedBox(height: 16),

        // Paquete Final Recomendado + Confianza del Modelo
        Card(
          elevation: 2,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
          child: Padding(
            padding: const EdgeInsets.all(18.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: Colors.green.shade100,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        'PAQUETE FINAL RECOMENDADO',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.bold,
                          color: Colors.green.shade900,
                        ),
                      ),
                    ),
                    const Spacer(),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: Colors.indigo.shade50,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: Colors.indigo.shade200),
                      ),
                      child: Text(
                        'Confianza ML: ${rec.confianzaPorcentaje.toStringAsFixed(1)}%',
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.bold,
                          color: Colors.indigo.shade900,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  paq.nombre.isNotEmpty ? paq.nombre : rec.claseRecomendada,
                  style: const TextStyle(fontSize: 21, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 4),
                Text(
                  'Código de catálogo: ${rec.claseRecomendada}',
                  style: TextStyle(color: Colors.grey.shade600, fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 8),
                Text(paq.descripcion),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: Colors.green.shade50,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text('Precio Total', style: TextStyle(fontSize: 12)),
                            Text(
                              '\$${paq.precio.toStringAsFixed(2)} MXN',
                              style: TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.bold,
                                color: Colors.green.shade800,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: Colors.blue.shade50,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text('Duración del Paquete', style: TextStyle(fontSize: 12)),
                            Text(
                              '${paq.duracionMinutos} minutos',
                              style: TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.bold,
                                color: Colors.blue.shade900,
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
            color: corregido ? Colors.amber.shade50 : Colors.teal.shade50,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(
              color: corregido ? Colors.amber.shade600 : Colors.teal.shade400,
              width: 1.5,
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(
                    corregido ? Icons.rule_rounded : Icons.verified_rounded,
                    color: corregido ? Colors.amber.shade900 : Colors.teal.shade800,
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
                        color: corregido ? Colors.amber.shade900 : Colors.teal.shade900,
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
                      backgroundColor: Colors.grey.shade200,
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
                style: const TextStyle(fontSize: 14, height: 1.4),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),

        // Ranking de alternativas (predict_proba)
        Card(
          elevation: 2,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
          child: Padding(
            padding: const EdgeInsets.all(18.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Ranking de Probabilidades del Modelo (.joblib)',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 4),
                Text(
                  'Distribución completa calculada por RandomForestClassifier (predict_proba):',
                  style: TextStyle(fontSize: 12, color: Colors.grey.shade600),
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
                                  fontWeight: (esElegidaFinal || esPredichaML)
                                      ? FontWeight.bold
                                      : FontWeight.normal,
                                ),
                              ),
                            ),
                            if (esElegidaFinal)
                              Container(
                                margin: const EdgeInsets.only(right: 6),
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                decoration: BoxDecoration(
                                  color: Colors.green.shade100,
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Text(
                                  'Final',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.bold,
                                    color: Colors.green.shade900,
                                  ),
                                ),
                              ),
                            if (esPredichaML && corregido)
                              Container(
                                margin: const EdgeInsets.only(right: 6),
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                decoration: BoxDecoration(
                                  color: Colors.indigo.shade100,
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Text(
                                  'Top ML',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.bold,
                                    color: Colors.indigo.shade900,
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
                            backgroundColor: Colors.grey.shade200,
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
          elevation: 1,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          child: Padding(
            padding: const EdgeInsets.all(16.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Parámetros del Vehículo Evaluados',
                  style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 10,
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
        Icon(icon, size: 16),
        const SizedBox(width: 4),
        Text('$label: ', style: const TextStyle(fontSize: 12)),
        Text(value, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
      ],
    );
  }
}

