/// Modelo de datos para un Paquete de Servicio del catálogo del Autolavado.
/// Mapea el JSON devuelto por GET /api/catalogo/ y GET /api/catalogo/<id>/.
class PaqueteServicio {
  final int id;
  final String codigo;
  final String nombre;
  final String descripcion;
  final double precio;
  final int duracionMinutos;
  final bool incluyeInterior;
  final bool incluyeEncerado;

  const PaqueteServicio({
    required this.id,
    required this.codigo,
    required this.nombre,
    required this.descripcion,
    required this.precio,
    required this.duracionMinutos,
    required this.incluyeInterior,
    required this.incluyeEncerado,
  });

  factory PaqueteServicio.fromJson(Map<String, dynamic> json) {
    return PaqueteServicio(
      id: (json['id'] as num?)?.toInt() ?? 0,
      codigo: json['codigo']?.toString() ?? '',
      nombre: json['nombre']?.toString() ?? '',
      descripcion: json['descripcion']?.toString() ?? '',
      precio: (json['precio'] as num?)?.toDouble() ?? 0.0,
      duracionMinutos: (json['duracion_minutos'] as num?)?.toInt() ?? 0,
      incluyeInterior: json['incluye_interior'] == true,
      incluyeEncerado: json['incluye_encerado'] == true,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'codigo': codigo,
      'nombre': nombre,
      'descripcion': descripcion,
      'precio': precio,
      'duracion_minutos': duracionMinutos,
      'incluye_interior': incluyeInterior,
      'incluye_encerado': incluyeEncerado,
    };
  }
}

