import 'paquete_servicio.dart';

/// Representa un elemento dentro de `ranking_alternativas` devuelto por `predict_proba`.
class AlternativaRanking {
  final String paquete;
  final double probabilidad;

  const AlternativaRanking({
    required this.paquete,
    required this.probabilidad,
  });

  factory AlternativaRanking.fromJson(Map<String, dynamic> json) {
    return AlternativaRanking(
      paquete: json['paquete']?.toString() ?? '',
      probabilidad: (json['probabilidad'] as num?)?.toDouble() ?? 0.0,
    );
  }

  double get porcentaje => probabilidad * 100.0;
}

/// Representa el bloque `entradas` enviado y registrado en una orden de lavado.
class EntradasVehiculo {
  final int tamanoVehiculo;
  final int nivelSuciedad;
  final int diasSinLavar;
  final bool tienePeloMascota;
  final int tiempoDisponibleMin;

  const EntradasVehiculo({
    required this.tamanoVehiculo,
    required this.nivelSuciedad,
    required this.diasSinLavar,
    required this.tienePeloMascota,
    required this.tiempoDisponibleMin,
  });

  factory EntradasVehiculo.fromJson(Map<String, dynamic> json) {
    return EntradasVehiculo(
      tamanoVehiculo: (json['tamano_vehiculo'] as num?)?.toInt() ?? 1,
      nivelSuciedad: (json['nivel_suciedad'] as num?)?.toInt() ?? 1,
      diasSinLavar: (json['dias_sin_lavar'] as num?)?.toInt() ?? 0,
      tienePeloMascota: json['tiene_pelo_mascota'] == true || json['tiene_pelo_mascota'] == 1,
      tiempoDisponibleMin: (json['tiempo_disponible_min'] as num?)?.toInt() ?? 30,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'tamano_vehiculo': tamanoVehiculo,
      'nivel_suciedad': nivelSuciedad,
      'dias_sin_lavar': diasSinLavar,
      'tiene_pelo_mascota': tienePeloMascota,
      'tiempo_disponible_min': tiempoDisponibleMin,
    };
  }

  String get etiquetaTamano {
    switch (tamanoVehiculo) {
      case 1:
        return 'Compacto (1)';
      case 2:
        return 'Sedán (2)';
      case 3:
        return 'SUV (3)';
      case 4:
        return 'Pickup / Van (4)';
      default:
        return 'Tamaño $tamanoVehiculo';
    }
  }
}

/// Representa el bloque `recomendacion` (salida del modelo .joblib + Reglas Strategy).
class DetalleRecomendacion {
  final String claseRecomendada;
  final String prediccionOriginalModelo;
  final double confianza;
  final bool corregidoPorReglas;
  final String explicacionRegla;
  final List<AlternativaRanking> rankingAlternativas;

  const DetalleRecomendacion({
    required this.claseRecomendada,
    required this.prediccionOriginalModelo,
    required this.confianza,
    required this.corregidoPorReglas,
    required this.explicacionRegla,
    required this.rankingAlternativas,
  });

  factory DetalleRecomendacion.fromJson(Map<String, dynamic> json) {
    final rawRanking = json['ranking_alternativas'] as List<dynamic>? ?? [];
    return DetalleRecomendacion(
      claseRecomendada: json['clase_recomendada']?.toString() ?? '',
      prediccionOriginalModelo: json['prediccion_original_modelo']?.toString() ?? '',
      confianza: (json['confianza'] as num?)?.toDouble() ?? 0.0,
      corregidoPorReglas: json['corregido_por_reglas'] == true,
      explicacionRegla: json['explicacion_regla']?.toString() ?? '',
      rankingAlternativas: rawRanking
          .whereType<Map<String, dynamic>>()
          .map(AlternativaRanking.fromJson)
          .toList(),
    );
  }

  double get confianzaPorcentaje => confianza * 100.0;
}

/// Modelo completo de `OrdenLavado` que mapea el contrato JSON de:
/// - POST /api/recomendar/
/// - GET /api/ordenes/<folio>/
class OrdenLavado {
  final String folio;
  final String nombreCliente;
  final String placas;
  final EntradasVehiculo entradas;
  final DetalleRecomendacion recomendacion;
  final PaqueteServicio paqueteDetalle;
  final String creadoEn;

  const OrdenLavado({
    required this.folio,
    required this.nombreCliente,
    required this.placas,
    required this.entradas,
    required this.recomendacion,
    required this.paqueteDetalle,
    required this.creadoEn,
  });

  factory OrdenLavado.fromJson(Map<String, dynamic> json) {
    return OrdenLavado(
      folio: json['folio']?.toString() ?? '',
      nombreCliente: json['nombre_cliente']?.toString() ?? '',
      placas: json['placas']?.toString() ?? '',
      entradas: EntradasVehiculo.fromJson(
        (json['entradas'] as Map<String, dynamic>?) ?? const {},
      ),
      recomendacion: DetalleRecomendacion.fromJson(
        (json['recomendacion'] as Map<String, dynamic>?) ?? const {},
      ),
      paqueteDetalle: PaqueteServicio.fromJson(
        (json['paquete_detalle'] as Map<String, dynamic>?) ?? const {},
      ),
      creadoEn: json['creado_en']?.toString() ?? '',
    );
  }
}

