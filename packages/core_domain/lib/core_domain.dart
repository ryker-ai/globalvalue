library core_domain;

/// Non-negotiable Section 0 guardrail: no deterministic language allowed.
class ProbabilisticGuardrail {
  static const String disclaimerEs = 'Escenario estadístico, no garantía.';
  static const String disclaimerEn = 'Statistical scenario, not a guarantee.';

  static final List<RegExp> _forbiddenPatterns = [
    RegExp(r'\bprecio\s+objetivo\b', caseSensitive: false),
    RegExp(r'\bva\s+a\s+subir\b', caseSensitive: false),
    RegExp(r'\bva\s+a\s+bajar\b', caseSensitive: false),
    RegExp(r'\bvender\s+ahora\b', caseSensitive: false),
    RegExp(r'\bgarantizado\b', caseSensitive: false),
    RegExp(r'\bprice\s+target\b', caseSensitive: false),
    RegExp(r'\bwill\s+rise\b', caseSensitive: false),
    RegExp(r'\bsell\s+now\b', caseSensitive: false),
  ];

  static bool isCompliant(String text) {
    return !_forbiddenPatterns.any((p) => p.hasMatch(text));
  }

  static void assertCompliant(String text) {
    if (!isCompliant(text)) {
      throw ArgumentError(
        'Deterministic phrasing is forbidden by GlobalValue Section 0: "$text"',
      );
    }
  }
}

class BacktestMetrics {
  const BacktestMetrics({
    required this.horizonDays,
    required this.mae,
    required this.mape,
    required this.rmse,
    required this.intervalCoverage,
    required this.targetCoverage,
    required this.sampleCount,
    required this.conformalCalibrated,
  });

  final int horizonDays;
  final double mae;
  final double mape;
  final double rmse;
  final double intervalCoverage;
  final double targetCoverage;
  final int sampleCount;
  final bool conformalCalibrated;

  factory BacktestMetrics.fromJson(Map<String, dynamic> json) {
    return BacktestMetrics(
      horizonDays: (json['horizon_days'] as num).toInt(),
      mae: (json['mae'] as num).toDouble(),
      mape: (json['mape'] as num).toDouble(),
      rmse: (json['rmse'] as num).toDouble(),
      intervalCoverage: (json['interval_coverage'] as num).toDouble(),
      targetCoverage: (json['target_coverage'] as num? ?? 0.80).toDouble(),
      sampleCount: (json['sample_count'] as num).toInt(),
      conformalCalibrated: json['conformal_calibrated'] as bool? ?? false,
    );
  }
}

class ProbabilisticForecast {
  const ProbabilisticForecast({
    required this.ticker,
    required this.horizonDays,
    required this.status,
    required this.modelVersion,
    required this.disclaimer,
    required this.source,
    this.currentPrice,
    this.p10,
    this.p50,
    this.p90,
    this.directionProb,
    this.volatility,
    this.maxDrawdownScenario,
    this.calibrationCoverage,
    this.conformalCalibrated = false,
    this.backtest,
    this.reason,
  });

  final String ticker;
  final int horizonDays;
  final String status; // ok | insufficient_data
  final double? currentPrice;
  final double? p10;
  final double? p50;
  final double? p90;
  final double? directionProb;
  final double? volatility;
  final double? maxDrawdownScenario;
  final String modelVersion;
  final double? calibrationCoverage;
  final bool conformalCalibrated;
  final BacktestMetrics? backtest;
  final String disclaimer;
  final String source;
  final String? reason;

  bool get isInsufficientData => status != 'ok' || p10 == null || p50 == null || p90 == null;

  bool get hasValidQuantileOrder => !isInsufficientData && p10! <= p50! && p50! <= p90!;

  factory ProbabilisticForecast.fromJson(Map<String, dynamic> json) {
    return ProbabilisticForecast(
      ticker: json['ticker'] as String,
      horizonDays: (json['horizon_days'] as num).toInt(),
      status: json['status'] as String,
      currentPrice: (json['current_price'] as num?)?.toDouble(),
      p10: (json['p10'] as num?)?.toDouble(),
      p50: (json['p50'] as num?)?.toDouble(),
      p90: (json['p90'] as num?)?.toDouble(),
      directionProb: (json['direction_prob'] as num?)?.toDouble(),
      volatility: (json['volatility'] as num?)?.toDouble(),
      maxDrawdownScenario: (json['max_drawdown_scenario'] as num?)?.toDouble(),
      modelVersion: json['model_version'] as String? ?? 'chronos-3',
      calibrationCoverage: (json['calibration_coverage'] as num?)?.toDouble(),
      conformalCalibrated: json['conformal_calibrated'] as bool? ?? false,
      backtest: json['backtest'] != null
          ? BacktestMetrics.fromJson(json['backtest'] as Map<String, dynamic>)
          : null,
      disclaimer: json['disclaimer'] as String? ?? ProbabilisticGuardrail.disclaimerEs,
      source: json['source'] as String? ?? 'Chronos-3',
      reason: json['reason'] as String?,
    );
  }
}

class SignalCondition {
  const SignalCondition({
    required this.name,
    required this.met,
    required this.actualValue,
    required this.threshold,
    required this.evaluatedAt,
  });

  final String name;
  final bool met;
  final String actualValue;
  final String threshold;
  final String evaluatedAt;

  factory SignalCondition.fromJson(Map<String, dynamic> json) {
    return SignalCondition(
      name: json['name'] as String,
      met: json['met'] as bool,
      actualValue: '${json['actual_value']}',
      threshold: json['threshold'] as String,
      evaluatedAt: json['evaluated_at'] as String? ?? '',
    );
  }
}

class ConditionalSignal {
  const ConditionalSignal({
    required this.ticker,
    required this.signalType,
    required this.label,
    required this.historicalHitRate,
    required this.lowReliability,
    required this.conditions,
    required this.disclaimer,
  });

  final String ticker;
  final String signalType;
  final String label;
  final double historicalHitRate;
  final bool lowReliability;
  final List<SignalCondition> conditions;
  final String disclaimer;

  factory ConditionalSignal.fromJson(Map<String, dynamic> json) {
    final label = json['label'] as String;
    ProbabilisticGuardrail.assertCompliant(label);
    return ConditionalSignal(
      ticker: json['ticker'] as String,
      signalType: json['signal_type'] as String,
      label: label,
      historicalHitRate: (json['historical_hit_rate'] as num).toDouble(),
      lowReliability: json['low_reliability'] as bool? ?? false,
      conditions: (json['conditions'] as List<dynamic>? ?? [])
          .map((e) => SignalCondition.fromJson(e as Map<String, dynamic>))
          .toList(),
      disclaimer: json['disclaimer'] as String? ?? ProbabilisticGuardrail.disclaimerEs,
    );
  }
}

class BuffettScore {
  const BuffettScore({
    required this.total,
    required this.valuation,
    required this.quality,
    required this.moat,
    required this.growth,
    required this.dividendYears,
    required this.dividendYieldPct,
    required this.chowderNumber,
    required this.sustainableDividend,
    required this.moatTags,
  });

  final double total;
  final double valuation;
  final double quality;
  final double moat;
  final double growth;
  final int dividendYears;
  final double dividendYieldPct;
  final double chowderNumber;
  final bool sustainableDividend;
  final List<String> moatTags;

  factory BuffettScore.fromJson(Map<String, dynamic> json) {
    final div = json['dividend_summary'] as Map<String, dynamic>? ?? {};
    final tags = (json['moat_tags'] as List<dynamic>? ?? [])
        .map((e) => '${(e as Map<String, dynamic>)['tag']}')
        .where((t) => t != 'none')
        .toList();
    return BuffettScore(
      total: (json['total'] as num).toDouble(),
      valuation: (json['valuation'] as num).toDouble(),
      quality: (json['quality'] as num).toDouble(),
      moat: (json['moat'] as num).toDouble(),
      growth: (json['growth'] as num).toDouble(),
      dividendYears: (div['consecutive_years'] as num? ?? 0).toInt(),
      dividendYieldPct: (div['ttm_yield_pct'] as num? ?? 0).toDouble(),
      chowderNumber: (div['chowder_number'] as num? ?? 0).toDouble(),
      sustainableDividend: div['sustainable'] as bool? ?? false,
      moatTags: tags,
    );
  }
}
