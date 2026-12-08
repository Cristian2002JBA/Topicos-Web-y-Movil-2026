import 'package:flutter/material.dart';
import '../controllers/autolavado_controller.dart';
import '../models/mensaje_asistente.dart';

/// Vista de Chat Integrado con el Asistente Inteligente (Proyecto 2).
/// - Lista de burbujas (usuario / asistente) con desplazamiento automático.
/// - Muestra de forma discreta la `intencion` detectada y su porcentaje de confianza.
/// - Muestra botones de acceso directo cuando `accion_sugerida` indica navegar
///   a `recomendar`, `catalogo` o `consulta_folio`.
class ChatAsistenteView extends StatefulWidget {
  final AutolavadoController controller;
  final void Function(String accion, String? folio) onAccionSugerida;

  const ChatAsistenteView({
    super.key,
    required this.controller,
    required this.onAccionSugerida,
  });

  @override
  State<ChatAsistenteView> createState() => _ChatAsistenteViewState();
}

class _ChatAsistenteViewState extends State<ChatAsistenteView> {
  final TextEditingController _mensajeController = TextEditingController();
  final ScrollController _scrollController = ScrollController();

  @override
  void dispose() {
    _mensajeController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _desplazarAlFinal() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 250),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _enviar([String? textoRapido]) async {
    final texto = (textoRapido ?? _mensajeController.text).trim();
    if (texto.isEmpty || widget.controller.enviandoMensajeAsistente) return;

    if (textoRapido == null) {
      _mensajeController.clear();
    }
    _desplazarAlFinal();

    await widget.controller.enviarMensajeAsistente(texto);
    _desplazarAlFinal();
  }

  String _etiquetaAccion(String accion) {
    switch (accion) {
      case 'recomendar':
        return 'Ir al Recomendador';
      case 'catalogo':
        return 'Ver Catálogo';
      case 'consulta_folio':
        return 'Ir a Consultar Folio';
      default:
        return 'Abrir sección';
    }
  }

  IconData _iconoAccion(String accion) {
    switch (accion) {
      case 'recomendar':
        return Icons.auto_awesome_rounded;
      case 'catalogo':
        return Icons.local_car_wash_rounded;
      case 'consulta_folio':
        return Icons.receipt_long_rounded;
      default:
        return Icons.arrow_forward_rounded;
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) {
        final ctrl = widget.controller;
        final mensajes = ctrl.mensajesChat;

        return Column(
          children: [
            // Barra de sugerencias rápidas para probar las intenciones
            Container(
              width: double.infinity,
              padding: const EdgeInsets.fromLTRB(12, 10, 12, 8),
              decoration: BoxDecoration(
                color: Theme.of(context).colorScheme.surfaceContainerLowest,
                border: Border(
                  bottom: BorderSide(color: Colors.grey.shade300),
                ),
              ),
              child: SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: [
                    ActionChip(
                      label: const Text('Precios y paquetes'),
                      onPressed: () => _enviar('Cuales son los precios y duracion de los paquetes?'),
                    ),
                    const SizedBox(width: 8),
                    ActionChip(
                      label: const Text('Revisar folio LAV-8F3A12'),
                      onPressed: () => _enviar('Cual es el estado del folio LAV-8F3A12?'),
                    ),
                    const SizedBox(width: 8),
                    ActionChip(
                      label: const Text('Por qué corregido por reglas'),
                      onPressed: () => _enviar('Por que me salio express en el folio LAV-8F3A12?'),
                    ),
                    const SizedBox(width: 8),
                    ActionChip(
                      label: const Text('Pedir recomendación'),
                      onPressed: () => _enviar('Que paquete me recomiendas para mi camioneta?'),
                    ),
                  ],
                ),
              ),
            ),

            // Lista de burbujas del chat
            Expanded(
              child: ListView.builder(
                controller: _scrollController,
                padding: const EdgeInsets.all(14),
                itemCount: mensajes.length + (ctrl.enviandoMensajeAsistente ? 1 : 0),
                itemBuilder: (context, index) {
                  if (index == mensajes.length) {
                    return const Align(
                      alignment: Alignment.centerLeft,
                      child: Padding(
                        padding: EdgeInsets.symmetric(vertical: 8.0),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(strokeWidth: 2.2),
                            ),
                            SizedBox(width: 10),
                            Text(
                              'El asistente está consultando el servidor...',
                              style: TextStyle(fontSize: 13, fontStyle: FontStyle.italic),
                            ),
                          ],
                        ),
                      ),
                    );
                  }

                  final msg = mensajes[index];
                  return _BurbujaChatWidget(
                    mensaje: msg,
                    etiquetaAccion: msg.accionSugerida != null
                        ? _etiquetaAccion(msg.accionSugerida!)
                        : null,
                    iconoAccion: msg.accionSugerida != null
                        ? _iconoAccion(msg.accionSugerida!)
                        : null,
                    onPresionarAccion: msg.accionSugerida != null
                        ? () => widget.onAccionSugerida(
                              msg.accionSugerida!,
                              msg.folioConsultado,
                            )
                        : null,
                  );
                },
              ),
            ),

            // Campo de texto y botón enviar
            SafeArea(
              top: false,
              child: Container(
                padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
                decoration: BoxDecoration(
                  color: Theme.of(context).colorScheme.surface,
                  border: Border(top: BorderSide(color: Colors.grey.shade300)),
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _mensajeController,
                        textInputAction: TextInputAction.send,
                        enabled: !ctrl.enviandoMensajeAsistente,
                        onSubmitted: (_) => _enviar(),
                        decoration: InputDecoration(
                          hintText: 'Escribe tu pregunta o folio (ej. LAV-8F3A12)...',
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(24),
                          ),
                          contentPadding: const EdgeInsets.symmetric(
                            horizontal: 16,
                            vertical: 12,
                          ),
                          isDense: true,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    IconButton.filled(
                      tooltip: 'Enviar mensaje',
                      onPressed: ctrl.enviandoMensajeAsistente ? null : () => _enviar(),
                      icon: ctrl.enviandoMensajeAsistente
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : const Icon(Icons.send_rounded),
                    ),
                  ],
                ),
              ),
            ),
          ],
        );
      },
    );
  }
}

class _BurbujaChatWidget extends StatelessWidget {
  final MensajeChat mensaje;
  final String? etiquetaAccion;
  final IconData? iconoAccion;
  final VoidCallback? onPresionarAccion;

  const _BurbujaChatWidget({
    required this.mensaje,
    this.etiquetaAccion,
    this.iconoAccion,
    this.onPresionarAccion,
  });

  @override
  Widget build(BuildContext context) {
    final esUsuario = mensaje.esUsuario;
    final esquema = Theme.of(context).colorScheme;

    final colorFondo = esUsuario
        ? esquema.primaryContainer
        : (mensaje.esError ? Colors.red.shade50 : esquema.surfaceContainerHighest);

    final colorTexto = esUsuario
        ? esquema.onPrimaryContainer
        : (mensaje.esError ? Colors.red.shade900 : esquema.onSurface);

    return Align(
      alignment: esUsuario ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: MediaQuery.of(context).size.width * 0.82,
        ),
        child: Container(
          margin: const EdgeInsets.only(bottom: 12),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          decoration: BoxDecoration(
            color: colorFondo,
            borderRadius: BorderRadius.only(
              topLeft: const Radius.circular(16),
              topRight: const Radius.circular(16),
              bottomLeft: Radius.circular(esUsuario ? 16 : 4),
              bottomRight: Radius.circular(esUsuario ? 4 : 16),
            ),
            border: mensaje.esError
                ? Border.all(color: Colors.red.shade300)
                : null,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                mensaje.texto,
                style: TextStyle(color: colorTexto, fontSize: 14.5, height: 1.35),
              ),
              if (!esUsuario &&
                  mensaje.accionSugerida != null &&
                  etiquetaAccion != null &&
                  onPresionarAccion != null) ...[
                const SizedBox(height: 10),
                FilledButton.tonalIcon(
                  onPressed: onPresionarAccion,
                  icon: Icon(iconoAccion ?? Icons.arrow_forward_rounded, size: 18),
                  label: Text(etiquetaAccion!),
                ),
              ],
              if (!esUsuario &&
                  mensaje.intencion != null &&
                  mensaje.confianza != null) ...[
                const SizedBox(height: 6),
                Text(
                  'Intención: ${mensaje.intencion} • ${(mensaje.confianza! * 100).toStringAsFixed(1)}% de confianza',
                  style: TextStyle(
                    fontSize: 11,
                    color: Colors.grey.shade700,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
