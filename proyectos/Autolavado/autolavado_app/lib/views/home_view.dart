import 'package:flutter/material.dart';
import '../controllers/autolavado_controller.dart';
import '../theme/autolavado_theme.dart';
import 'catalogo_view.dart';
import 'chat_asistente_view.dart';
import 'consulta_folio_view.dart';
import 'formulario_recomendacion_view.dart';

/// Contenedor principal responsivo (Web escritorio y Móvil) con navegación unificada
/// y configuración en tiempo de ejecución de la URL base del Gateway / Backend.
class HomeView extends StatefulWidget {
  final AutolavadoController controller;

  const HomeView({super.key, required this.controller});

  @override
  State<HomeView> createState() => _HomeViewState();
}

class _HomeViewState extends State<HomeView> with SingleTickerProviderStateMixin {
  int _indiceActual = 0;
  late final TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 4, vsync: this);
    _tabController.addListener(() {
      if (!_tabController.indexIsChanging && _tabController.index != _indiceActual) {
        setState(() {
          _indiceActual = _tabController.index;
        });
      }
    });
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  void _seleccionarPestana(int index) {
    if (index == _indiceActual) return;
    setState(() {
      _indiceActual = index;
    });
    if (_tabController.index != index) {
      _tabController.animateTo(index);
    }
  }

  void _mostrarDialogoConfigurarRed() {
    final textCtrl = TextEditingController(
      text: widget.controller.apiClient.baseUrl,
    );

    showDialog(
      context: context,
      builder: (ctx) {
        return AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
          title: const Row(
            children: [
              Icon(Icons.settings_ethernet_rounded, color: AutolavadoColors.brandIndigo),
              SizedBox(width: 10),
              Expanded(
                child: Text(
                  'Configurar URL del Servidor',
                  style: TextStyle(fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Ajusta la dirección base del API Gateway / Backend Django en tiempo de ejecución:',
                style: TextStyle(fontSize: 13, color: AutolavadoColors.inkMuted),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: textCtrl,
                decoration: const InputDecoration(
                  labelText: 'URL Base (sin /api al final)',
                  hintText: 'http://127.0.0.1:8000',
                ),
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                children: [
                  ActionChip(
                    label: const Text('Web/Desktop (127.0.0.1:8000)'),
                    onPressed: () => textCtrl.text = 'http://127.0.0.1:8000',
                  ),
                  ActionChip(
                    label: const Text('Emulador Android (10.0.2.2:8000)'),
                    onPressed: () => textCtrl.text = 'http://10.0.2.2:8000',
                  ),
                ],
              ),
              const SizedBox(height: 10),
              const Text(
                'En celular físico por Wi-Fi usa http://<IP_DE_TU_PC>:8000',
                style: TextStyle(fontSize: 11.5, color: AutolavadoColors.inkMuted),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Cancelar'),
            ),
            FilledButton(
              onPressed: () {
                widget.controller.apiClient.updateBaseUrl(textCtrl.text);
                widget.controller.cargarCatalogo();
                Navigator.pop(ctx);
                setState(() {});
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(
                    content: Text(
                      'URL actualizada a: ${widget.controller.apiClient.baseUrl}',
                    ),
                  ),
                );
              },
              child: const Text('Guardar y Conectar'),
            ),
          ],
        );
      },
    );
  }

  void _manejarAccionAsistente(String accion, String? folio) {
    switch (accion) {
      case 'catalogo':
        _seleccionarPestana(0);
        break;
      case 'recomendar':
        _seleccionarPestana(1);
        break;
      case 'consulta_folio':
        _seleccionarPestana(2);
        break;
    }

    if (accion == 'consulta_folio' && folio != null && folio.isNotEmpty) {
      widget.controller.buscarPorFolio(folio);
    }
  }

  String _textoCortoApi() {
    return widget.controller.apiClient.baseUrl
        .replaceFirst('http://', '')
        .replaceFirst('https://', '');
  }

  Widget _construirTopBarEscritorio() {
    return Container(
      height: 70,
      padding: const EdgeInsets.symmetric(horizontal: 24),
      decoration: const BoxDecoration(
        color: Colors.white,
        border: Border(
          bottom: BorderSide(color: AutolavadoColors.brandBorder, width: 1),
        ),
      ),
      child: Row(
        children: [
          Container(
            width: 36,
            height: 36,
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [AutolavadoColors.brandIndigo, AutolavadoColors.foamMagenta],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(10),
            ),
            child: const Icon(Icons.local_car_wash_rounded, color: Colors.white, size: 20),
          ),
          const SizedBox(width: 12),
          const Text(
            'Autolavado Inteligente',
            style: TextStyle(
              color: AutolavadoColors.brandIndigo,
              fontWeight: FontWeight.w800,
              fontSize: 16,
              letterSpacing: 0.4,
            ),
          ),
          const SizedBox(width: 8),
          const Text(
            'Car Wash',
            style: TextStyle(
              color: AutolavadoColors.brandLavender,
              fontStyle: FontStyle.italic,
              fontFamily: 'serif',
              fontSize: 17,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(width: 20),
          Expanded(
            child: TabBar(
              controller: _tabController,
              isScrollable: true,
              tabAlignment: TabAlignment.center,
              dividerColor: Colors.transparent,
              indicatorColor: AutolavadoColors.brandIndigo,
              indicatorWeight: 2.5,
              labelColor: AutolavadoColors.brandIndigo,
              unselectedLabelColor: AutolavadoColors.inkMuted,
              labelStyle: const TextStyle(
                fontWeight: FontWeight.w700,
                fontSize: 13.5,
                letterSpacing: 0.3,
              ),
              unselectedLabelStyle: const TextStyle(
                fontWeight: FontWeight.w500,
                fontSize: 13.5,
              ),
              onTap: _seleccionarPestana,
              tabs: const [
                Tab(text: 'Catálogo'),
                Tab(text: 'Recomendar'),
                Tab(text: 'Consultar Folio'),
                Tab(text: 'Asistente'),
              ],
            ),
          ),
          const SizedBox(width: 12),
          Tooltip(
            message: 'Configurar URL del Servidor Django',
            child: FilledButton.icon(
              onPressed: _mostrarDialogoConfigurarRed,
              style: FilledButton.styleFrom(
                backgroundColor: AutolavadoColors.brandLavender,
                foregroundColor: Colors.white,
                elevation: 0,
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              ),
              icon: const Icon(Icons.settings_ethernet_rounded, size: 17),
              label: Text(
                'API: ${_textoCortoApi()}',
                style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12.5),
              ),
            ),
          ),
        ],
      ),
    );
  }

  PreferredSizeWidget _construirAppBarMovil() {
    return AppBar(
      backgroundColor: Colors.white,
      surfaceTintColor: Colors.transparent,
      bottom: const PreferredSize(
        preferredSize: Size.fromHeight(1),
        child: Divider(height: 1, thickness: 1, color: AutolavadoColors.brandBorder),
      ),
      title: Row(
        children: [
          Container(
            width: 34,
            height: 34,
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [AutolavadoColors.brandIndigo, AutolavadoColors.foamMagenta],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(10),
            ),
            child: const Icon(Icons.local_car_wash_rounded, color: Colors.white, size: 19),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Autolavado Inteligente',
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontWeight: FontWeight.w800,
                    fontSize: 16.5,
                    color: AutolavadoColors.brandIndigo,
                  ),
                ),
                Text(
                  'API: ${widget.controller.apiClient.baseUrl}',
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 11,
                    color: AutolavadoColors.inkMuted,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
      actions: [
        Padding(
          padding: const EdgeInsets.only(right: 8.0),
          child: IconButton(
            tooltip: 'Configurar URL del Servidor Django',
            onPressed: _mostrarDialogoConfigurarRed,
            style: IconButton.styleFrom(
              backgroundColor: AutolavadoColors.brandLavenderSoft,
              foregroundColor: AutolavadoColors.brandIndigo,
            ),
            icon: const Icon(Icons.settings_ethernet_rounded),
          ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final paginas = [
      CatalogoView(
        controller: widget.controller,
        onIrARecomendar: () => _seleccionarPestana(1),
      ),
      FormularioRecomendacionView(controller: widget.controller),
      ConsultaFolioView(controller: widget.controller),
      ChatAsistenteView(
        controller: widget.controller,
        onAccionSugerida: _manejarAccionAsistente,
      ),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        final esEscritorio = constraints.maxWidth >= 840;

        return Scaffold(
          appBar: esEscritorio ? null : _construirAppBarMovil(),
          body: Column(
            children: [
              if (esEscritorio) _construirTopBarEscritorio(),
              Expanded(
                child: IndexedStack(
                  index: _indiceActual,
                  children: paginas,
                ),
              ),
            ],
          ),
          bottomNavigationBar: esEscritorio
              ? null
              : NavigationBar(
                  selectedIndex: _indiceActual,
                  onDestinationSelected: _seleccionarPestana,
                  destinations: const [
                    NavigationDestination(
                      icon: Icon(Icons.local_car_wash_outlined),
                      selectedIcon: Icon(Icons.local_car_wash_rounded),
                      label: 'Catálogo',
                    ),
                    NavigationDestination(
                      icon: Icon(Icons.auto_awesome_outlined),
                      selectedIcon: Icon(Icons.auto_awesome_rounded),
                      label: 'Recomendar',
                    ),
                    NavigationDestination(
                      icon: Icon(Icons.receipt_long_outlined),
                      selectedIcon: Icon(Icons.receipt_long_rounded),
                      label: 'Consultar Folio',
                    ),
                    NavigationDestination(
                      icon: Icon(Icons.smart_toy_outlined),
                      selectedIcon: Icon(Icons.smart_toy_rounded),
                      label: 'Asistente',
                    ),
                  ],
                ),
        );
      },
    );
  }
}
