import 'dart:convert';

/// Generates self-contained TradingView Lightweight Charts v4 HTML with a
/// semi-transparent P10–P90 probabilistic uncertainty band and P50 median line,
/// ready for `webview_flutter` (Android/iOS/macOS) or Web iframe embedding.
class TradingViewLightweightBridge {
  static String buildHtml({
    required String ticker,
    required List<double> historicalCloses,
    required double p10,
    required double p50,
    required double p90,
    String disclaimer = 'Escenario estadístico, no garantía.',
  }) {
    final now = DateTime.now().toUtc();
    final histSeries = <Map<String, dynamic>>[];
    for (var i = 0; i < historicalCloses.length; i++) {
      final d = now.subtract(Duration(days: historicalCloses.length - i));
      histSeries.add({
        'time': '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}',
        'value': historicalCloses[i],
      });
    }
    final futureDate = now.add(const Duration(days: 60));
    final futureStr =
        '${futureDate.year}-${futureDate.month.toString().padLeft(2, '0')}-${futureDate.day.toString().padLeft(2, '0')}';
    final lastPt = histSeries.isNotEmpty ? histSeries.last : {'time': futureStr, 'value': p50};

    return '''
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <script src="https://unpkg.com/lightweight-charts@4.2.1/dist/lightweight-charts.standalone.production.js"></script>
  <style>
    body { margin: 0; font-family: system-ui, sans-serif; background: #0d1117; color: #e6edf3; }
    #chart { width: 100%; height: 280px; }
    .disclaimer { font-size: 11px; padding: 6px 12px; color: #8b949e; }
  </style>
</head>
<body>
  <div id="chart"></div>
  <div class="disclaimer">$ticker · P10: ${p10.toStringAsFixed(2)} | P50: ${p50.toStringAsFixed(2)} | P90: ${p90.toStringAsFixed(2)} · $disclaimer</div>
  <script>
    const chart = LightweightCharts.createChart(document.getElementById('chart'), {
      layout: { background: { color: '#0d1117' }, textColor: '#c9d1d9' },
      grid: { vertLines: { color: '#21262d' }, horzLines: { color: '#21262d' } },
      rightPriceScale: { borderColor: '#30363d' },
      timeScale: { borderColor: '#30363d' }
    });
    const hist = chart.addLineSeries({ color: '#58a6ff', lineWidth: 2 });
    hist.setData(${jsonEncode(histSeries)});
    const p90Line = chart.addLineSeries({ color: 'rgba(46, 160, 67, 0.7)', lineStyle: 2 });
    p90Line.setData([${jsonEncode(lastPt)}, { time: '$futureStr', value: $p90 }]);
    const p50Line = chart.addLineSeries({ color: '#d29922', lineWidth: 2 });
    p50Line.setData([${jsonEncode(lastPt)}, { time: '$futureStr', value: $p50 }]);
    const p10Line = chart.addLineSeries({ color: 'rgba(248, 81, 73, 0.7)', lineStyle: 2 });
    p10Line.setData([${jsonEncode(lastPt)}, { time: '$futureStr', value: $p10 }]);
    chart.timeScale().fitContent();
  </script>
</body>
</html>
''';
  }
}
