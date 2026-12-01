import 'package:flutter/foundation.dart';
import '../models/mensaje_asistente.dart';
import '../models/orden_lavado.dart';
import '../models/paquete_servicio.dart';
import '../services/api_client.dart';

/// Controlador MVC que coordina las peticiones entre las Vistas (lib/views/)
/// y el servicio de red (lib/services/api_client.dart), gestionando estados de carga y error.
class AutolavadoController extends ChangeNotifier {
  final ApiClient apiClient;

  AutolavadoController({required this.apiClient});

  // Estado del Catálogo
  List<PaqueteServicio> paquetes = [];
  bool cargandoCatalogo = false;
  String? errorCatalogo;

  // Estado de Recomendación / Creación de Orden
  bool enviandoRecomendacion = false;
  String? errorRecomendacion;
  OrdenLavado? ultimaOrdenGenerada;

  // Estado de Consulta por Folio
  bool buscandoFolio = false;
  String? errorConsultaFolio;
  OrdenLavado? ordenConsultada;

  // Estado del Chat con el Asistente Inteligente (Proyecto 2)
  final List<MensajeChat> mensajesChat = [
    MensajeChat(
      texto:
          'Hola, soy el Asistente Inteligente del Autolavado. Puedo consultar '
          'precios del catálogo, revisar el estado de una orden por folio (ej. LAV-8F3A12), '
          'explicar resultados de recomendación o dirigirte al Recomendador oficial.',
      esUsuario: false,
      fecha: DateTime.now(),
    ),
  ];
  bool enviandoMensajeAsistente = false;
  String? errorAsistente;

  Future<void> cargarCatalogo({String? query}) async {
    cargandoCatalogo = true;
    errorCatalogo = null;
    notifyListeners();

    try {
      paquetes = await apiClient.obtenerCatalogo(query: query);
    } catch (e) {
      errorCatalogo = e.toString();
    } finally {
      cargandoCatalogo = false;
      notifyListeners();
    }
  }

  Future<OrdenLavado?> solicitarRecomendacion({
    required String nombreCliente,
    required String placas,
    required EntradasVehiculo entradas,
  }) async {
    enviandoRecomendacion = true;
    errorRecomendacion = null;
    notifyListeners();

    try {
      final orden = await apiClient.recomendarYCrearOrden(
        nombreCliente: nombreCliente,
        placas: placas,
        entradas: entradas,
      );
      ultimaOrdenGenerada = orden;
      ordenConsultada = orden;
      return orden;
    } catch (e) {
      errorRecomendacion = e.toString();
      return null;
    } finally {
      enviandoRecomendacion = false;
      notifyListeners();
    }
  }

  Future<OrdenLavado?> buscarPorFolio(String folio) async {
    buscandoFolio = true;
    errorConsultaFolio = null;
    notifyListeners();

    try {
      final orden = await apiClient.consultarOrdenPorFolio(folio);
      ordenConsultada = orden;
      return orden;
    } catch (e) {
      ordenConsultada = null;
      errorConsultaFolio = e.toString();
      return null;
    } finally {
      buscandoFolio = false;
      notifyListeners();
    }
  }

  Future<void> enviarMensajeAsistente(String mensaje) async {
    final textoLimpio = mensaje.trim();
    if (textoLimpio.isEmpty) return;

    mensajesChat.add(
      MensajeChat(
        texto: textoLimpio,
        esUsuario: true,
        fecha: DateTime.now(),
      ),
    );
    enviandoMensajeAsistente = true;
    errorAsistente = null;
    notifyListeners();

    try {
      final resp = await apiClient.enviarMensajeAsistente(textoLimpio);
      mensajesChat.add(
        MensajeChat(
          texto: resp.respuesta,
          esUsuario: false,
          intencion: resp.intencion,
          confianza: resp.confianza,
          folioConsultado: resp.folioConsultado,
          accionSugerida: resp.accionSugerida,
          fecha: DateTime.now(),
        ),
      );
    } catch (e) {
      errorAsistente = e.toString();
      mensajesChat.add(
        MensajeChat(
          texto: e.toString(),
          esUsuario: false,
          esError: true,
          fecha: DateTime.now(),
        ),
      );
    } finally {
      enviandoMensajeAsistente = false;
      notifyListeners();
    }
  }
}

