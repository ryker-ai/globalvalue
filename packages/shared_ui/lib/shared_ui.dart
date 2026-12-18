library shared_ui;

export 'tradingview_bridge.dart';

import 'dart:math' as math;

import 'package:core_domain/core_domain.dart';
import 'package:flutter/material.dart';

/// Interactive probabilistic fan chart (Module B3):
/// Displays historical prices + semi-transparent P10–P90 uncertainty band +
/// P50 median + adjustable band-width slider + fixed non-guarantee disclaimer.
class ProbabilisticBandChart extends StatefulWidget {
  const ProbabilisticBandChart({
    super.key,
    required this.history,
    required this.forecast,
    this.currencySymbol = '\$',
  });

  final List<double> history;
  final ProbabilisticForecast forecast;
  final String currencySymbol;

  @override
  State<ProbabilisticBandChart> createState() => _ProbabilisticBandChartState();
}

class _ProbabilisticBandChartState extends State<ProbabilisticBandChart> {
  double _uncertaintyScale = 1.0;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final fc = widget.forecast;

    if (fc.isInsufficientData) {
      return Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(Icons.info_outline, color: theme.colorScheme.secondary),
                  const SizedBox(width: 8),
                  Text('Datos insuficientes', style: theme.textTheme.titleMedium),
                ],
              ),
              const SizedBox(height: 8),
              Text(
                fc.reason ??
                    'No hay suficiente histórico validado para estimar una distribución probabilística.',
                style: theme.textTheme.bodyMedium,
              ),
            ],
          ),
        ),
      );
    }

    final p50 = fc.p50!;
    final p10 = p50 - (p50 - fc.p10!) * _uncertaintyScale;
    final p90 = p50 + (fc.p90! - p50) * _uncertaintyScale;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  '${fc.ticker} · Escenario ${fc.horizonDays}d (${fc.modelVersion})',
                  style: theme.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w600),
                ),
                if (fc.conformalCalibrated)
                  Chip(
                    label: const Text('Calibrado Conformal'),
                    visualDensity: VisualDensity.compact,
                    backgroundColor: theme.colorScheme.primaryContainer,
                  ),
              ],
            ),
            const SizedBox(height: 12),
            SizedBox(
              height: 180,
              width: double.infinity,
              child: CustomPaint(
                painter: _FanChartPainter(
                  history: widget.history,
                  p10: p10,
                  p50: p50,
                  p90: p90,
                  lineColor: theme.colorScheme.primary,
                  bandColor: theme.colorScheme.primary.withValues(alpha: 0.22),
                  medianColor: theme.colorScheme.tertiary,
                ),
              ),
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 12,
              runSpacing: 8,
              children: [
                _MetricPill(label: 'P10 (pesimista)', value: '${widget.currencySymbol}${p10.toStringAsFixed(2)}'),
                _MetricPill(label: 'P50 (mediana)', value: '${widget.currencySymbol}${p50.toStringAsFixed(2)}'),
                _MetricPill(label: 'P90 (optimista)', value: '${widget.currencySymbol}${p90.toStringAsFixed(2)}'),
                if (fc.directionProb != null)
                  _MetricPill(
                    label: 'Prob. alcista',
                    value: '${(fc.directionProb! * 100).toStringAsFixed(1)}%',
                  ),
                if (fc.volatility != null)
                  _MetricPill(
                    label: 'Volatilidad anual',
                    value: '${(fc.volatility! * 100).toStringAsFixed(1)}%',
                  ),
                if (fc.maxDrawdownScenario != null)
                  _MetricPill(
                    label: 'Max DD escenario',
                    value: '${(fc.maxDrawdownScenario! * 100).toStringAsFixed(1)}%',
                  ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                const Text('Ancho banda incertidumbre:'),
                Expanded(
                  child: Slider(
                    value: _uncertaintyScale,
                    min: 0.6,
                    max: 1.5,
                    divisions: 9,
                    label: '${(_uncertaintyScale * 100).round()}%',
                    onChanged: (v) => setState(() => _uncertaintyScale = v),
                  ),
                ),
              ],
            ),
            if (fc.backtest != null) ...[
              const Divider(),
              Text(
                'Precisión histórica (backtesting 24m, n=${fc.backtest!.sampleCount}): '
                'MAE ${fc.backtest!.mae.toStringAsFixed(2)} · '
                'MAPE ${fc.backtest!.mape.toStringAsFixed(1)}% · '
                'RMSE ${fc.backtest!.rmse.toStringAsFixed(2)} · '
                'Cobertura P10–P90 ${(fc.backtest!.intervalCoverage * 100).toStringAsFixed(1)}% (obj. 80%)',
                style: theme.textTheme.bodySmall,
              ),
            ],
            const SizedBox(height: 6),
            Text(
              '${fc.disclaimer} · Fuente: ${fc.source}',
              style: theme.textTheme.labelSmall?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
                fontStyle: FontStyle.italic,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _MetricPill extends StatelessWidget {
  const _MetricPill({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: theme.colorScheme.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(label, style: theme.textTheme.labelSmall),
          Text(value, style: theme.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.bold)),
        ],
      ),
    );
  }
}

class _FanChartPainter extends CustomPainter {
  _FanChartPainter({
    required this.history,
    required this.p10,
    required this.p50,
    required this.p90,
    required this.lineColor,
    required this.bandColor,
    required this.medianColor,
  });

  final List<double> history;
  final double p10;
  final double p50;
  final double p90;
  final Color lineColor;
  final Color bandColor;
  final Color medianColor;

  @override
  void paint(Canvas canvas, Size size) {
    if (history.isEmpty) return;
    final allVals = [...history, p10, p50, p90];
    final minY = allVals.reduce(math.min) * 0.98;
    final maxY = allVals.reduce(math.max) * 1.02;
    final spanY = math.max(maxY - minY, 1e-6);

    final histWidth = size.width * 0.72;
    double toY(double v) => size.height - ((v - minY) / spanY) * size.height;

    final histPath = Path();
    for (var i = 0; i < history.length; i++) {
      final x = (i / math.max(history.length - 1, 1)) * histWidth;
      final y = toY(history[i]);
      if (i == 0) {
        histPath.moveTo(x, y);
      } else {
        histPath.lineTo(x, y);
      }
    }
    canvas.drawPath(
      histPath,
      Paint()
        ..color = lineColor
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.0,
    );

    final startX = histWidth;
    final startY = toY(history.last);
    final endX = size.width;

    // Semi-transparent P10-P90 uncertainty fan
    final fanPath = Path()
      ..moveTo(startX, startY)
      ..lineTo(endX, toY(p90))
      ..lineTo(endX, toY(p10))
      ..close();
    canvas.drawPath(fanPath, Paint()..color = bandColor);

    // P50 median dashed/solid line
    canvas.drawLine(
      Offset(startX, startY),
      Offset(endX, toY(p50)),
      Paint()
        ..color = medianColor
        ..strokeWidth = 2.2,
    );
  }

  @override
  bool shouldRepaint(covariant _FanChartPainter oldDelegate) =>
      oldDelegate.p10 != p10 || oldDelegate.p50 != p50 || oldDelegate.p90 != p90;
}

/// Module D2: Horizon Risk Index thermometer (calma <30, tensión 30-59, crisis >=60).
class HorizonRiskThermometer extends StatelessWidget {
  const HorizonRiskThermometer({
    super.key,
    required this.score,
    required this.regime,
    this.source = 'Horizon Risk Index (0–100)',
  });

  final double score;
  final String regime;
  final String source;

  Color _regimeColor() {
    if (score < 30) return Colors.green.shade600;
    if (score < 60) return Colors.amber.shade700;
    return Colors.red.shade700;
  }

  @override
  Widget build(BuildContext context) {
    final color = _regimeColor();
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 8,
              runSpacing: 6,
              children: [
                Text('Riesgo Geopolítico Global', style: Theme.of(context).textTheme.titleSmall),
                Chip(
                  label: Text('${score.toStringAsFixed(1)} / 100 · ${regime.toUpperCase()}'),
                  backgroundColor: color.withValues(alpha: 0.15),
                  labelStyle: TextStyle(color: color, fontWeight: FontWeight.bold),
                ),
              ],
            ),
            const SizedBox(height: 8),
            LinearProgressIndicator(
              value: (score / 100).clamp(0.0, 1.0),
              minHeight: 10,
              color: color,
              borderRadius: BorderRadius.circular(6),
            ),
            const SizedBox(height: 6),
            Text(
              'Calma <30 · Tensión 30–59 · Crisis ≥60 · Fuente: $source',
              style: Theme.of(context).textTheme.labelSmall,
            ),
          ],
        ),
      ),
    );
  }
}

/// Module E4: Signal card with historical hit rate, <50% dimming, and condition list.
class SignalExplainabilityCard extends StatelessWidget {
  const SignalExplainabilityCard({super.key, required this.signal});

  final ConditionalSignal signal;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final dimmed = signal.lowReliability;

    return Opacity(
      opacity: dimmed ? 0.62 : 1.0,
      child: Card(
        child: ExpansionTile(
          title: Row(
            children: [
              Expanded(
                child: Text(
                  signal.label,
                  style: theme.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w600),
                ),
              ),
              Chip(
                label: Text('Acierto 24m: ${(signal.historicalHitRate * 100).toStringAsFixed(0)}%'),
                visualDensity: VisualDensity.compact,
              ),
            ],
          ),
          subtitle: dimmed
              ? Text(
                  'Baja fiabilidad histórica (<50%) · ${signal.disclaimer}',
                  style: theme.textTheme.labelSmall?.copyWith(color: theme.colorScheme.error),
                )
              : Text(signal.disclaimer, style: theme.textTheme.labelSmall),
          children: [
            for (final c in signal.conditions)
              ListTile(
                dense: true,
                leading: Icon(
                  c.met ? Icons.check_circle : Icons.radio_button_unchecked,
                  color: c.met ? Colors.teal : theme.colorScheme.outline,
                  size: 18,
                ),
                title: Text(c.name, style: theme.textTheme.bodySmall),
                trailing: Text(
                  '${c.actualValue} (${c.threshold})',
                  style: theme.textTheme.labelSmall,
                ),
              ),
          ],
        ),
      ),
    );
  }
}


/// Phase 2 & 3.8: Accessible skeleton placeholder replacing generic spinners.
class SkeletonCard extends StatelessWidget {
  const SkeletonCard({super.key, this.height = 96, this.label = 'Cargando contenido'});
  final double height;
  final String label;

  @override
  Widget build(BuildContext context) {
    final base = Theme.of(context).colorScheme.surfaceContainerHighest;
    return Semantics(
      label: label,
      child: Card(
        child: Container(
          height: height,
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisAlignment: MainAxisAlignment.spaceEvenly,
            children: [
              Container(height: 14, width: 160, decoration: BoxDecoration(color: base, borderRadius: BorderRadius.circular(6))),
              Container(height: 12, width: double.infinity, decoration: BoxDecoration(color: base, borderRadius: BorderRadius.circular(6))),
              Container(height: 12, width: 220, decoration: BoxDecoration(color: base, borderRadius: BorderRadius.circular(6))),
            ],
          ),
        ),
      ),
    );
  }
}

/// Phase 2: Explicit, non-intrusive offline indicator banner in plain language.
class OfflineModeBanner extends StatelessWidget {
  const OfflineModeBanner({super.key, required this.onRetry});
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Material(
      color: scheme.secondaryContainer,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        child: Row(
          children: [
            Icon(Icons.wifi_off, size: 18, color: scheme.onSecondaryContainer),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                'Modo sin conexión: ves datos guardados en tu dispositivo. Se sincronizarán al recuperar red.',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSecondaryContainer),
              ),
            ),
            TextButton(onPressed: onRetry, child: const Text('Reintentar')),
          ],
        ),
      ),
    );
  }
}

/// Phase 2: Friendly empty/error state in plain language with actionable guidance.
class EmptyStateCard extends StatelessWidget {
  const EmptyStateCard({
    super.key,
    required this.icon,
    required this.title,
    required this.message,
    this.actionLabel,
    this.onAction,
  });

  final IconData icon;
  final String title;
  final String message;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 36, color: theme.colorScheme.primary),
            const SizedBox(height: 10),
            Text(title, style: theme.textTheme.titleMedium, textAlign: TextAlign.center),
            const SizedBox(height: 6),
            Text(message, style: theme.textTheme.bodySmall, textAlign: TextAlign.center),
            if (actionLabel != null && onAction != null) ...[
              const SizedBox(height: 12),
              FilledButton.tonal(onPressed: onAction, child: Text(actionLabel!)),
            ],
          ],
        ),
      ),
    );
  }
}


/// Bloque 8.4: Mathematical 4-Price Valuation Widget (Ideal / Bueno / Regular / Caro) with traffic light.
class PriceValuation4Card extends StatelessWidget {
  const PriceValuation4Card({super.key, required this.data});
  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    if (data['status'] != 'ok') {
      return EmptyStateCard(
        icon: Icons.calculate_outlined,
        title: 'Datos insuficientes para valoración',
        message: '${data['reason'] ?? 'No hay datos fundamentales verificados.'}',
      );
    }
    final sem = '${data['semaforo'] ?? 'AMARILLO'}';
    final semColor = sem == 'VERDE' ? Colors.green.shade700 : (sem == 'ROJO' ? Colors.red.shade700 : Colors.amber.shade800);
    final cur = '${data['currency'] ?? 'USD'}';

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Wrap(
              spacing: 8,
              runSpacing: 6,
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                Text('Estimación Matemática de 4 Precios', style: theme.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.bold)),
                Chip(
                  label: Text('$sem · ${data['zona'] ?? ''}'),
                  backgroundColor: semColor.withValues(alpha: 0.16),
                  labelStyle: TextStyle(color: semColor, fontWeight: FontWeight.bold),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 10,
              runSpacing: 8,
              children: [
                _MetricPill(label: 'Actual', value: '${data['current_price']} $cur'),
                _MetricPill(label: 'Precio Bueno (Margen)', value: '${data['precio_bueno']} $cur'),
                _MetricPill(label: 'Precio Ideal (Intrínseco)', value: '${data['precio_ideal']} $cur'),
                _MetricPill(label: 'Precio Regular (Media)', value: '${data['precio_regular']} $cur'),
                _MetricPill(label: 'Precio Caro', value: '${data['precio_caro']} $cur'),
              ],
            ),
            const SizedBox(height: 8),
            Text('${data['explicacion_llana'] ?? ''}', style: theme.textTheme.bodySmall),
            const SizedBox(height: 6),
            Text(
              '${data['disclaimer'] ?? 'Estimación matemática informativa, no asesoramiento financiero.'}',
              style: theme.textTheme.labelSmall?.copyWith(fontStyle: FontStyle.italic),
            ),
          ],
        ),
      ),
    );
  }
}

/// Bloque 7.2: Real-time Quote Ticker Bar with market status, last updated time, and delay warning.
class LiveQuoteTickerBar extends StatelessWidget {
  const LiveQuoteTickerBar({super.key, required this.quote, required this.onRefresh});
  final Map<String, dynamic> quote;
  final VoidCallback onRefresh;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final chg = (quote['change_pct'] as num? ?? 0).toDouble();
    final isOpen = quote['market_status'] == 'OPEN';
    final isDelayed = quote['is_delayed'] == true;

    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        child: Wrap(
          spacing: 10,
          runSpacing: 6,
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${quote['symbol']} · ${quote['price']} ${quote['currency'] ?? 'USD'} (${chg >= 0 ? '+' : ''}${chg.toStringAsFixed(2)}%)',
                  style: theme.textTheme.titleSmall?.copyWith(
                    fontWeight: FontWeight.bold,
                    color: chg >= 0 ? Colors.green.shade700 : Colors.red.shade700,
                  ),
                ),
                Text(
                  'Última actualización: ${quote['updated_at'] ?? 'Ahora'} · ${isDelayed ? (quote['delay_warning'] ?? 'Datos con retraso') : 'Tiempo real'}',
                  style: theme.textTheme.labelSmall,
                ),
              ],
            ),
            Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Chip(
                  label: Text(isOpen ? 'Mercado ABIERTO' : 'Mercado CERRADO'),
                  visualDensity: VisualDensity.compact,
                ),
                IconButton(
                  icon: const Icon(Icons.refresh, size: 18),
                  tooltip: 'Actualizar cotización ahora',
                  onPressed: onRefresh,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
