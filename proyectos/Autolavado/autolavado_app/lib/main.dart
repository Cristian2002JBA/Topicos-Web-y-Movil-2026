import 'package:flutter/material.dart';
import 'controllers/autolavado_controller.dart';
import 'services/api_client.dart';
import 'theme/autolavado_theme.dart';
import 'views/home_view.dart';

void main() {
  final apiClient = ApiClient();
  final controller = AutolavadoController(apiClient: apiClient);
  runApp(AutolavadoApp(controller: controller));
}

class AutolavadoApp extends StatelessWidget {
  final AutolavadoController controller;

  const AutolavadoApp({super.key, required this.controller});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Autolavado Inteligente',
      debugShowCheckedModeBanner: false,
      theme: AutolavadoTheme.lightTheme(),
      home: HomeView(controller: controller),
    );
  }
}

