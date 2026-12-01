import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../models/mensaje_asistente.dart';
import '../models/orden_lavado.dart';
import '../models/paquete_servicio.dart';

/// Excepción personalizada para errores de red o respuestas no exitosas del backend.
class ApiException implements Exception {
  final String message;
  final int? statusCode;

  const ApiException(this.message, {this.statusCode});

  @override
  String toString() => message;
}

/// Cliente HTTP centralizado para comunicarse con el monolito Django.
/// - Permite configurar la URL base en tiempo de ejecución desde la UI.
/// - Maneja timeouts explícitos y errores de conexión.
/// - La app solo consume JSON; jamás ejecuta modelos ni reglas localmente.
class ApiClient extends ChangeNotifier {
  String _baseUrl;
  final Duration timeoutDuration;

  ApiClient({
    String? initialBaseUrl,
    this.timeoutDuration = const Duration(seconds: 12),
  }) : _baseUrl = initialBaseUrl ?? _defaultBaseUrl();

  static String _defaultBaseUrl() {
    if (kIsWeb) {
      return 'http://127.0.0.1:8000';
    }
    if (defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000';
    }
    return 'http://127.0.0.1:8000';
  }

  String get baseUrl => _baseUrl;

  /// Actualiza la URL base en tiempo de ejecución y notifica a las vistas.
  void updateBaseUrl(String newUrl) {
    var cleaned = newUrl.trim();
    while (cleaned.endsWith('/')) {
      cleaned = cleaned.substring(0, cleaned.length - 1);
    }
    if (cleaned.endsWith('/api')) {
      cleaned = cleaned.substring(0, cleaned.length - 4);
    }
    if (cleaned.isNotEmpty) {
      _baseUrl = cleaned;
      notifyListeners();
    }
  }

  Uri _buildUri(String path, [Map<String, String>? queryParameters]) {
    final normalizedPath = path.startsWith('/') ? path : '/$path';
    final uri = Uri.parse('$_baseUrl$normalizedPath');
    if (queryParameters != null && queryParameters.isNotEmpty) {
      return uri.replace(queryParameters: queryParameters);
    }
    return uri;
  }

  /// GET /api/catalogo/?q=texto
  Future<List<PaqueteServicio>> obtenerCatalogo({String? query}) async {
    final params = <String, String>{};
    if (query != null && query.trim().isNotEmpty) {
      params['q'] = query.trim();
    }

    final uri = _buildUri('/api/catalogo/', params);
    try {
      final response = await http
          .get(uri, headers: {'Accept': 'application/json'})
          .timeout(timeoutDuration);

      if (response.statusCode == 200) {
        final decoded = jsonDecode(utf8.decode(response.bodyBytes));
        if (decoded is List) {
          return decoded
              .whereType<Map<String, dynamic>>()
              .map(PaqueteServicio.fromJson)
              .toList();
        }
        throw const ApiException('Formato de catálogo inesperado en la respuesta JSON.');
      } else {
        throw ApiException(
          _extraerMensajeError(response, 'Error al consultar el catálogo de paquetes.'),
          statusCode: response.statusCode,
        );
      }
    } on TimeoutException {
      throw ApiException(
        'Tiempo de espera agotado al conectar con $_baseUrl. Verifica que el servidor Django esté activo.',
      );
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
        'No fue posible conectar con $_baseUrl. Verifica la URL base y que Django esté ejecutándose ($e).',
      );
    }
  }

  /// GET /api/catalogo/<id>/
  Future<PaqueteServicio> obtenerDetallePaquete(int id) async {
    final uri = _buildUri('/api/catalogo/$id/');
    try {
      final response = await http
          .get(uri, headers: {'Accept': 'application/json'})
          .timeout(timeoutDuration);

      if (response.statusCode == 200) {
        final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
        return PaqueteServicio.fromJson(decoded);
      } else {
        throw ApiException(
          _extraerMensajeError(response, 'No se pudo obtener el detalle del paquete #$id.'),
          statusCode: response.statusCode,
        );
      }
    } on TimeoutException {
      throw ApiException(
        'Tiempo de espera agotado al consultar el paquete #$id en $_baseUrl.',
      );
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException('Error de red al consultar detalle del paquete: $e');
    }
  }

  /// POST /api/recomendar/
  /// Envía los datos del cliente y del vehículo para que el backend ejecute
  /// el modelo .joblib + Reglas Strategy, registre la orden en SQLite y devuelva el JSON (HTTP 201).
  Future<OrdenLavado> recomendarYCrearOrden({
    required String nombreCliente,
    required String placas,
    required EntradasVehiculo entradas,
  }) async {
    final uri = _buildUri('/api/recomendar/');
    final bodyMap = {
      'nombre_cliente': nombreCliente.trim(),
      'placas': placas.trim().toUpperCase(),
      'tamano_vehiculo': entradas.tamanoVehiculo,
      'nivel_suciedad': entradas.nivelSuciedad,
      'dias_sin_lavar': entradas.diasSinLavar,
      'tiene_pelo_mascota': entradas.tienePeloMascota,
      'tiempo_disponible_min': entradas.tiempoDisponibleMin,
      'entradas': entradas.toJson(),
    };

    try {
      final response = await http
          .post(
            uri,
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              'Accept': 'application/json',
            },
            body: jsonEncode(bodyMap),
          )
          .timeout(timeoutDuration);

      if (response.statusCode == 201 || response.statusCode == 200) {
        final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
        return OrdenLavado.fromJson(decoded);
      } else {
        throw ApiException(
          _extraerMensajeError(response, 'No se pudo procesar la recomendación y orden.'),
          statusCode: response.statusCode,
        );
      }
    } on TimeoutException {
      throw ApiException(
        'Tiempo de espera agotado al enviar la solicitud a $_baseUrl/api/recomendar/.',
      );
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
        'Error de conexión al comunicarse con $_baseUrl/api/recomendar/: $e',
      );
    }
  }

  /// GET /api/ordenes/<folio>/
  Future<OrdenLavado> consultarOrdenPorFolio(String folio) async {
    final folioLimpio = folio.trim().toUpperCase();
    final uri = _buildUri('/api/ordenes/$folioLimpio/');

    try {
      final response = await http
          .get(uri, headers: {'Accept': 'application/json'})
          .timeout(timeoutDuration);

      if (response.statusCode == 200) {
        final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
        return OrdenLavado.fromJson(decoded);
      } else if (response.statusCode == 404) {
        throw ApiException(
          'No existe ninguna orden registrada con el folio "$folioLimpio".',
          statusCode: 404,
        );
      } else {
        throw ApiException(
          _extraerMensajeError(response, 'Error al consultar el folio $folioLimpio.'),
          statusCode: response.statusCode,
        );
      }
    } on TimeoutException {
      throw ApiException(
        'Tiempo de espera agotado al buscar el folio $folioLimpio en $_baseUrl.',
      );
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
        'Error de red al consultar el folio $folioLimpio: $e',
      );
    }
  }

  /// POST /api/asistente/
  /// Envía el mensaje del usuario al asistente inteligente en Django y retorna
  /// la respuesta estructurada por AsistenteRespuestaAdapter.
  Future<RespuestaAsistente> enviarMensajeAsistente(String mensaje) async {
    final uri = _buildUri('/api/asistente/');
    try {
      final response = await http
          .post(
            uri,
            headers: {
              'Content-Type': 'application/json; charset=UTF-8',
              'Accept': 'application/json',
            },
            body: jsonEncode({'mensaje': mensaje.trim()}),
          )
          .timeout(timeoutDuration);

      if (response.statusCode == 200) {
        final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
        return RespuestaAsistente.fromJson(decoded);
      } else {
        throw ApiException(
          _extraerMensajeError(response, 'No se pudo obtener respuesta del asistente.'),
          statusCode: response.statusCode,
        );
      }
    } on TimeoutException {
      throw ApiException(
        'Tiempo de espera agotado al consultar el asistente en $_baseUrl/api/asistente/.',
      );
    } on ApiException {
      rethrow;
    } catch (e) {
      throw ApiException(
        'Error de conexión al comunicarse con $_baseUrl/api/asistente/: $e',
      );
    }
  }

  String _extraerMensajeError(http.Response response, String fallback) {
    try {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      if (decoded is Map<String, dynamic> && decoded['error'] != null) {
        return decoded['error'].toString();
      }
    } catch (_) {}
    return '$fallback (HTTP ${response.statusCode})';
  }
}

