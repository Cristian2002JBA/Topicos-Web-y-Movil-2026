import 'package:flutter/material.dart';

/// Paleta inspirada en una estética limpia de Car Wash:
/// blanco luminoso, índigo real, lavanda suave y acentos de espuma magenta/morada.
class AutolavadoColors {
  static const Color brandIndigo = Color(0xFF3E359E);
  static const Color brandIndigoDark = Color(0xFF282173);
  static const Color brandLavender = Color(0xFFA8A3E8);
  static const Color brandLavenderSoft = Color(0xFFEFEEFB);
  static const Color brandBorder = Color(0xFFE3E0F4);

  static const Color foamDeepPurple = Color(0xFF4B1D68);
  static const Color foamMagenta = Color(0xFFB549A8);
  static const Color foamPink = Color(0xFFD972B9);

  static const Color canvasBg = Color(0xFFF9F8FD);
  static const Color surfaceWhite = Colors.white;
  static const Color inkDark = Color(0xFF1F1B3A);
  static const Color inkMuted = Color(0xFF666085);
  static const Color successGreen = Color(0xFF1E8759);
}

class AutolavadoTheme {
  static ThemeData lightTheme() {
    final scheme = ColorScheme.fromSeed(
      seedColor: AutolavadoColors.brandIndigo,
      brightness: Brightness.light,
    ).copyWith(
      primary: AutolavadoColors.brandIndigo,
      onPrimary: Colors.white,
      primaryContainer: AutolavadoColors.brandLavenderSoft,
      onPrimaryContainer: AutolavadoColors.brandIndigoDark,
      secondary: AutolavadoColors.brandLavender,
      onSecondary: Colors.white,
      surface: AutolavadoColors.surfaceWhite,
      surfaceContainerHighest: AutolavadoColors.brandLavenderSoft,
      outline: AutolavadoColors.brandBorder,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: AutolavadoColors.canvasBg,
      appBarTheme: const AppBarTheme(
        backgroundColor: AutolavadoColors.surfaceWhite,
        foregroundColor: AutolavadoColors.inkDark,
        elevation: 0,
        scrolledUnderElevation: 1,
        surfaceTintColor: Colors.transparent,
      ),
      cardTheme: CardThemeData(
        color: AutolavadoColors.surfaceWhite,
        elevation: 0,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: const BorderSide(color: AutolavadoColors.brandBorder, width: 1),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AutolavadoColors.surfaceWhite,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: AutolavadoColors.brandBorder),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: AutolavadoColors.brandBorder),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: AutolavadoColors.brandIndigo, width: 1.8),
        ),
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: AutolavadoColors.brandIndigo,
          foregroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 13),
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: Colors.white,
        side: const BorderSide(color: AutolavadoColors.brandBorder),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
      sliderTheme: SliderThemeData(
        activeTrackColor: AutolavadoColors.brandIndigo,
        inactiveTrackColor: AutolavadoColors.brandBorder,
        thumbColor: AutolavadoColors.brandIndigo,
        overlayColor: AutolavadoColors.brandIndigo.withValues(alpha: 0.14),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: AutolavadoColors.surfaceWhite,
        elevation: 4,
        surfaceTintColor: Colors.transparent,
        indicatorColor: AutolavadoColors.brandLavenderSoft,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return TextStyle(
            fontSize: 12,
            fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
            color: selected ? AutolavadoColors.brandIndigo : AutolavadoColors.inkMuted,
          );
        }),
        iconTheme: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return IconThemeData(
            color: selected ? AutolavadoColors.brandIndigo : AutolavadoColors.inkMuted,
          );
        }),
      ),
    );
  }
}
