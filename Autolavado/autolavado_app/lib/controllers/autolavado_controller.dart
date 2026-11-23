import 'package:flutter/foundation.dart';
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
}

