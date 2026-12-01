/// Modelo de respuesta del Asistente Inteligente (POST /api/asistente/).
/// Mapea el JSON uniforme producido por AsistenteRespuestaAdapter en Django.
class RespuestaAsistente {
  final String intencion;
  final double confianza;
  final String respuesta;
  final String? folioConsultado;
  final String? accionSugerida;
  final Map<String, dynamic> datosRelacionados;

  const RespuestaAsistente({
    required this.intencion,
    required this.confianza,
    required this.respuesta,
    this.folioConsultado,
    this.accionSugerida,
    this.datosRelacionados = const {},
  });

  factory RespuestaAsistente.fromJson(Map<String, dynamic> json) {
    return RespuestaAsistente(
      intencion: json['intencion']?.toString() ?? 'fuera_de_dominio',
      confianza: (json['confianza'] as num?)?.toDouble() ?? 0.0,
      respuesta: json['respuesta']?.toString() ?? '',
      folioConsultado: json['folio_consultado']?.toString(),
      accionSugerida: json['accion_sugerida']?.toString(),
      datosRelacionados: (json['datos_relacionados'] as Map<String, dynamic>?) ?? const {},
    );
  }

  double get confianzaPorcentaje => confianza * 100.0;
}

/// Representa una burbuja individual dentro de la conversación del chat en Flutter.
class MensajeChat {
  final String texto;
  final bool esUsuario;
  final String? intencion;
  final double? confianza;
  final String? folioConsultado;
  final String? accionSugerida;
  final bool esError;
  final DateTime fecha;

  const MensajeChat({
    required this.texto,
    required this.esUsuario,
    this.intencion,
    this.confianza,
    this.folioConsultado,
    this.accionSugerida,
    this.esError = false,
    required this.fecha,
  });
}
