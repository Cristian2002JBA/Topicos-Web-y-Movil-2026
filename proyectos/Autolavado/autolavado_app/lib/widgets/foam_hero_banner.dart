import 'package:flutter/material.dart';
import '../theme/autolavado_theme.dart';

/// Banner hero estilo "Car Wash" con textura pictórica de espuma púrpura/magenta,
/// líneas diagonales de enmarcado y burbujas blancas decorativas.
class FoamHeroBanner extends StatelessWidget {
  final VoidCallback onEvaluar;
  final bool compact;

  const FoamHeroBanner({
    super.key,
    required this.onEvaluar,
    this.compact = false,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      height: compact ? 142 : 172,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(22),
        boxShadow: [
          BoxShadow(
            color: AutolavadoColors.foamDeepPurple.withValues(alpha: 0.22),
            blurRadius: 18,
            offset: const Offset(0, 8),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(22),
        child: Stack(
          fit: StackFit.expand,
          children: [
            CustomPaint(
              painter: _CarWashFoamPainter(),
            ),
            Padding(
              padding: EdgeInsets.symmetric(
                horizontal: compact ? 18 : 28,
                vertical: compact ? 14 : 18,
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      crossAxisAlignment:
                          compact ? CrossAxisAlignment.start : CrossAxisAlignment.center,
                      children: [
                        Transform.rotate(
                          angle: -0.04,
                          child: Container(
                            width: compact ? 140 : 210,
                            height: 1.2,
                            color: Colors.white.withValues(alpha: 0.65),
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'EXPRESS • ML + STRATEGY',
                          style: TextStyle(
                            color: Colors.white.withValues(alpha: 0.92),
                            fontSize: compact ? 11 : 12.5,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 2.2,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          'Car Wash',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: compact ? 28 : 36,
                            fontWeight: FontWeight.w700,
                            fontStyle: FontStyle.italic,
                            fontFamily: 'serif',
                            height: 1.05,
                            shadows: [
                              Shadow(
                                color: Colors.black.withValues(alpha: 0.28),
                                blurRadius: 8,
                                offset: const Offset(0, 2),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 6),
                        if (compact)
                          Text(
                            'Catálogo en vivo y recomendación inteligente',
                            style: TextStyle(
                              color: Colors.white.withValues(alpha: 0.9),
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                            ),
                          )
                        else
                          Transform.rotate(
                            angle: -0.04,
                            child: Container(
                              width: 210,
                              height: 1.2,
                              color: Colors.white.withValues(alpha: 0.65),
                            ),
                          ),
                      ],
                    ),
                  ),
                  if (!compact) ...[
                    const SizedBox(width: 20),
                    FilledButton.icon(
                      onPressed: onEvaluar,
                      style: FilledButton.styleFrom(
                        backgroundColor: Colors.white,
                        foregroundColor: AutolavadoColors.brandIndigo,
                        padding: const EdgeInsets.symmetric(
                          horizontal: 20,
                          vertical: 14,
                        ),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(14),
                        ),
                      ),
                      icon: const Icon(Icons.auto_awesome_rounded, size: 18),
                      label: const Text(
                        'Evaluar mi vehículo',
                        style: TextStyle(fontWeight: FontWeight.w700),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _CarWashFoamPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;

    // Fondo degradado tipo espuma sobre cristal mojado
    final bgPaint = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [
          Color(0xFF47255C),
          AutolavadoColors.foamMagenta,
          AutolavadoColors.foamPink,
          AutolavadoColors.foamDeepPurple,
        ],
        stops: [0.0, 0.38, 0.72, 1.0],
      ).createShader(rect);
    canvas.drawRect(rect, bgPaint);

    // Manchas orgánicas de espuma translúcida y profundidad oscura
    final darkStream = Paint()
      ..color = const Color(0xFF2A0F3B).withValues(alpha: 0.35);
    canvas.drawOval(
      Rect.fromLTWH(size.width * 0.42, -size.height * 0.25, size.width * 0.34, size.height * 1.45),
      darkStream,
    );

    final softPinkGlow = Paint()
      ..color = const Color(0xFFF3B5E3).withValues(alpha: 0.28);
    canvas.drawCircle(
      Offset(size.width * 0.16, size.height * 0.32),
      size.height * 0.58,
      softPinkGlow,
    );
    canvas.drawCircle(
      Offset(size.width * 0.62, size.height * 0.78),
      size.height * 0.48,
      softPinkGlow,
    );

    // Gotas y microburbujas de jabón sutiles
    final speckPaint = Paint()..color = Colors.white.withValues(alpha: 0.20);
    final specks = <Offset>[
      Offset(size.width * 0.08, size.height * 0.76),
      Offset(size.width * 0.13, size.height * 0.24),
      Offset(size.width * 0.22, size.height * 0.64),
      Offset(size.width * 0.31, size.height * 0.22),
      Offset(size.width * 0.49, size.height * 0.72),
      Offset(size.width * 0.74, size.height * 0.22),
      Offset(size.width * 0.89, size.height * 0.68),
      Offset(size.width * 0.93, size.height * 0.36),
    ];
    for (var i = 0; i < specks.length; i++) {
      canvas.drawCircle(specks[i], i.isEven ? 5.5 : 3.2, speckPaint);
    }

    // Tres burbujas blancas con contorno en la esquina superior derecha
    final bubbleStroke = Paint()
      ..color = Colors.white.withValues(alpha: 0.85)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.0;

    final c1 = Offset(size.width * 0.84, size.height * 0.30);
    final c2 = Offset(size.width * 0.885, size.height * 0.22);
    final c3 = Offset(size.width * 0.805, size.height * 0.21);
    canvas.drawCircle(c1, 13, bubbleStroke);
    canvas.drawCircle(c2, 7.5, bubbleStroke);
    canvas.drawCircle(c3, 4.5, bubbleStroke);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
