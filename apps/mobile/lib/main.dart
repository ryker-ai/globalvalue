import 'package:core_domain/core_domain.dart';
import 'package:drive_sync/drive_sync.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_ui/shared_ui.dart';

import 'data/bff_client.dart';
import 'data/local/drift_schema.dart';

final bffClientProvider = Provider<GlobalValueBffClient>((ref) => GlobalValueBffClient());
final selectedTickerProvider = StateProvider<String>((ref) => 'V');
final screenerPresetProvider = StateProvider<String>((ref) => 'all');
final driveSyncStatusProvider = StateProvider<DriveSyncStatus>((ref) => DriveSyncStatus.synced);
final localeProvider = StateProvider<Locale>((ref) => const Locale('es'));

void main() {
  runApp(const ProviderScope(child: GlobalValueApp()));
}

class GlobalValueApp extends ConsumerWidget {
  const GlobalValueApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final locale = ref.watch(localeProvider);
    return MaterialApp(
      title: 'GlobalValue',
      debugShowCheckedModeBanner: false,
      locale: locale,
      supportedLocales: const [Locale('es'), Locale('en')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: const Color(0xFF0F4C5C),
        brightness: Brightness.light,
      ),
      darkTheme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: const Color(0xFF0F4C5C),
        brightness: Brightness.dark,
      ),
      home: const GlobalValueShell(),
    );
  }
}

class GlobalValueShell extends ConsumerStatefulWidget {
  const GlobalValueShell({super.key});

  @override
  ConsumerState<GlobalValueShell> createState() => _GlobalValueShellState();
}

class _GlobalValueShellState extends ConsumerState<GlobalValueShell> {
  int _tabIndex = 0;
  bool _onboardingDone = true;

  @override
  Widget build(BuildContext context) {
    if (!_onboardingDone) {
      return _OnboardingScreen(onComplete: () => setState(() => _onboardingDone = true));
    }

    final syncStatus = ref.watch(driveSyncStatusProvider);
    final screens = [
      _HomeScreen(onOpenTicker: (tk) {
        ref.read(selectedTickerProvider.notifier).state = tk;
        setState(() => _tabIndex = 2);
      }),
      _ScreenerScreen(onSelectTicker: (tk) {
        ref.read(selectedTickerProvider.notifier).state = tk;
        setState(() => _tabIndex = 2);
      }),
      const _StockAndPredictionScreen(),
      const _RealEstateScreen(),
      const _NewsAndGeopoliticsScreen(),
      const _PortfolioScreen(),
      _SettingsAndLegalScreen(onReplayOnboarding: () => setState(() => _onboardingDone = false)),
    ];

    return Scaffold(
      appBar: AppBar(
        title: const Text('GlobalValue'),
        actions: [
          Tooltip(
            message: 'Google Drive appDataFolder (AES-256) · ${syncStatus.name}',
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12),
              child: Row(
                children: [
                  Icon(
                    syncStatus == DriveSyncStatus.synced ? Icons.cloud_done : Icons.cloud_sync,
                    size: 20,
                  ),
                  const SizedBox(width: 4),
                  Text(syncStatus.name, style: Theme.of(context).textTheme.labelSmall),
                ],
              ),
            ),
          ),
        ],
      ),
      body: screens[_tabIndex],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (i) => setState(() => _tabIndex = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.filter_alt_outlined), label: 'Screener'),
          NavigationDestination(icon: Icon(Icons.show_chart), label: 'Predicción'),
          NavigationDestination(icon: Icon(Icons.home_work_outlined), label: 'Vivienda'),
          NavigationDestination(icon: Icon(Icons.public), label: 'Geopolítica'),
          NavigationDestination(icon: Icon(Icons.pie_chart_outline), label: 'Cartera'),
          NavigationDestination(icon: Icon(Icons.settings_outlined), label: 'Ajustes'),
        ],
      ),
    );
  }
}

class _OnboardingScreen extends StatefulWidget {
  const _OnboardingScreen({required this.onComplete});
  final VoidCallback onComplete;

  @override
  State<_OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends State<_OnboardingScreen> {
  int _step = 0;

  @override
  Widget build(BuildContext context) {
    final steps = [
      ('1/4 · Probabilidad, no certeza', 'Cada estimación muestra P10, P50, P90, probabilidad direccional y cobertura histórica.'),
      ('2/4 · Valor Buffett + Dividendos', 'Filtra empresas globales por valoración, calidad, moat y sostenibilidad de dividendos.'),
      ('3/4 · Geopolítica y Vivienda', 'Monitoriza el índice Horizon (230 países), calendario biquote y escenarios inmobiliarios.'),
      ('4/4 · Google Drive privado (AES-256)', 'Backup cifrado en drive.appdata sin consumir tu cuota de Drive.'),
    ];
    final current = steps[_step];
    return Scaffold(
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 460),
          child: Card(
            margin: const EdgeInsets.all(24),
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(current.$1, style: Theme.of(context).textTheme.titleLarge),
                  const SizedBox(height: 12),
                  Text(current.$2, textAlign: TextAlign.center),
                  const SizedBox(height: 24),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      if (_step > 0)
                        TextButton(
                          onPressed: () => setState(() => _step--),
                          child: const Text('Atrás'),
                        )
                      else
                        const SizedBox.shrink(),
                      FilledButton(
                        onPressed: () {
                          if (_step < steps.length - 1) {
                            setState(() => _step++);
                          } else {
                            widget.onComplete();
                          }
                        },
                        child: Text(_step < steps.length - 1 ? 'Siguiente' : 'Entrar a GlobalValue'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _HomeScreen extends ConsumerWidget {
  const _HomeScreen({required this.onOpenTicker});
  final ValueChanged<String> onOpenTicker;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final client = ref.watch(bffClientProvider);
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        FutureBuilder<Map<String, dynamic>>(
          future: client.fetchPortfolioPositions(),
          builder: (context, snap) {
            final summary = snap.data?['summary'] as Map<String, dynamic>?;
            final val = (summary?['total_value'] as num? ?? 99922.0).toDouble();
            final pnlPct = (summary?['total_pnl_pct'] as num? ?? 11.31).toDouble();
            return Card(
              child: ListTile(
                title: const Text('Cartera GlobalValue (Local-First)'),
                subtitle: Text(
                  'Valor estimado: \$${val.toStringAsFixed(0)} · P&L: ${pnlPct >= 0 ? '+' : ''}${pnlPct.toStringAsFixed(2)}% · Escenario estadístico',
                ),
                trailing: Chip(label: Text('${GlobalValueSchemaSql.requiredTables.length} tablas Drift')),
              ),
            );
          },
        ),
        const SizedBox(height: 8),
        FutureBuilder<Map<String, dynamic>>(
          future: client.fetchHorizonRisk(),
          builder: (context, snap) {
            final data = snap.data;
            return HorizonRiskThermometer(
              score: (data?['global_index'] as num? ?? 44.2).toDouble(),
              regime: (data?['regime'] as String? ?? 'tensión'),
              source: (data?['source'] as String? ?? 'Horizon Risk Index'),
            );
          },
        ),
        const SizedBox(height: 8),
        FutureBuilder<Map<String, dynamic>>(
          future: client.fetchStockDetail('V'),
          builder: (context, snap) {
            if (!snap.hasData) return const LinearProgressIndicator();
            final signal = ConditionalSignal.fromJson(snap.data!['signal'] as Map<String, dynamic>);
            return Column(
              children: [
                SignalExplainabilityCard(signal: signal),
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton.icon(
                    onPressed: () => onOpenTicker('V'),
                    icon: const Icon(Icons.open_in_new, size: 16),
                    label: const Text('Ver detalle y banda P10–P90 de V'),
                  ),
                ),
              ],
            );
          },
        ),
      ],
    );
  }
}

class _ScreenerScreen extends ConsumerStatefulWidget {
  const _ScreenerScreen({required this.onSelectTicker});
  final ValueChanged<String> onSelectTicker;

  @override
  ConsumerState<_ScreenerScreen> createState() => _ScreenerScreenState();
}

class _ScreenerScreenState extends ConsumerState<_ScreenerScreen> {
  final _searchCtrl = TextEditingController();

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final preset = ref.watch(screenerPresetProvider);
    final client = ref.watch(bffClientProvider);
    final presets = [
      ('all', 'Todos'),
      ('buffett_core', 'Buffett Core'),
      ('value_deep', 'Value Deep'),
      ('quality_growth', 'Quality Growth'),
      ('contrarian', 'Contrarian'),
      ('dividend_growers', 'Dividend Growers (Chowder ≥12)'),
    ];

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 0),
          child: TextField(
            controller: _searchCtrl,
            decoration: InputDecoration(
              hintText: 'Buscar ticker o empresa (ej. MSFT, ITX.MC, AAPL)...',
              prefixIcon: const Icon(Icons.search),
              suffixIcon: IconButton(
                icon: const Icon(Icons.arrow_forward),
                tooltip: 'Analizar ticker en vivo',
                onPressed: () {
                  final tk = _searchCtrl.text.trim().toUpperCase();
                  if (tk.isNotEmpty) widget.onSelectTicker(tk);
                },
              ),
              border: const OutlineInputBorder(),
              isDense: true,
            ),
            onChanged: (_) => setState(() {}),
            onSubmitted: (v) {
              if (v.trim().isNotEmpty) widget.onSelectTicker(v.trim().toUpperCase());
            },
          ),
        ),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              for (final p in presets)
                Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: ChoiceChip(
                    label: Text(p.$2),
                    selected: preset == p.$1,
                    onSelected: (_) => ref.read(screenerPresetProvider.notifier).state = p.$1,
                  ),
                ),
            ],
          ),
        ),
        Expanded(
          child: FutureBuilder<List<Map<String, dynamic>>>(
            future: client.fetchScreener(preset: preset, query: _searchCtrl.text),
            builder: (context, snap) {
              if (!snap.hasData) return const Center(child: CircularProgressIndicator());
              final items = snap.data!;
              if (items.isEmpty) {
                return Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Text('Sin coincidencias en caché local.'),
                      const SizedBox(height: 8),
                      if (_searchCtrl.text.trim().isNotEmpty)
                        FilledButton(
                          onPressed: () => widget.onSelectTicker(_searchCtrl.text.trim().toUpperCase()),
                          child: Text('Consultar ${_searchCtrl.text.trim().toUpperCase()} en vivo (yfinance/Eulerpool)'),
                        ),
                    ],
                  ),
                );
              }
              return ListView.builder(
                itemCount: items.length,
                itemBuilder: (context, idx) {
                  final item = items[idx];
                  final score = BuffettScore.fromJson(item['buffett_score'] as Map<String, dynamic>);
                  return ListTile(
                    title: Text('${item['ticker']} · ${item['name']}'),
                    subtitle: Text(
                      'Buffett ${score.total.toStringAsFixed(1)}/100 · '
                      'Div ${score.dividendYears}a (${score.dividendYieldPct}%) · '
                      'Chowder ${score.chowderNumber.toStringAsFixed(1)}',
                    ),
                    trailing: Text('${item['price']} ${item['currency']}'),
                    onTap: () => widget.onSelectTicker(item['ticker'] as String),
                  );
                },
              );
            },
          ),
        ),
      ],
    );
  }
}

class _StockAndPredictionScreen extends ConsumerStatefulWidget {
  const _StockAndPredictionScreen();

  @override
  ConsumerState<_StockAndPredictionScreen> createState() => _StockAndPredictionScreenState();
}

class _StockAndPredictionScreenState extends ConsumerState<_StockAndPredictionScreen> {
  String _horizon = '60d';
  String _model = 'chronos-3-small';

  @override
  Widget build(BuildContext context) {
    final ticker = ref.watch(selectedTickerProvider);
    final client = ref.watch(bffClientProvider);
    return FutureBuilder<Map<String, dynamic>>(
      future: client.fetchStockDetail(ticker, modelName: _model),
      builder: (context, snap) {
        if (!snap.hasData) return const Center(child: CircularProgressIndicator());
        final data = snap.data!;
        final history = (data['prices_tail_60d'] as List<dynamic>).map((e) => (e as num).toDouble()).toList();
        final forecastsMap = data['forecasts'] as Map<String, dynamic>;
        final forecast = ProbabilisticForecast.fromJson(
          (forecastsMap[_horizon] ?? forecastsMap['60d']) as Map<String, dynamic>,
        );
        final signal = ConditionalSignal.fromJson(data['signal'] as Map<String, dynamic>);
        final scoreJson = data['buffett_score'] as Map<String, dynamic>?;
        final score = scoreJson != null ? BuffettScore.fromJson(scoreJson) : null;

        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Wrap(
              spacing: 8,
              runSpacing: 8,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                SegmentedButton<String>(
                  segments: const [
                    ButtonSegment(value: '5d', label: Text('5d')),
                    ButtonSegment(value: '20d', label: Text('20d')),
                    ButtonSegment(value: '60d', label: Text('60d')),
                  ],
                  selected: {_horizon},
                  onSelectionChanged: (s) => setState(() => _horizon = s.first),
                ),
                DropdownButton<String>(
                  value: _model,
                  items: const [
                    DropdownMenuItem(value: 'chronos-3-small', child: Text('Chronos-3 (Steering)')),
                    DropdownMenuItem(value: 'chronos-2', child: Text('Chronos-2')),
                    DropdownMenuItem(value: 'kronos', child: Text('Kronos (Velas K)')),
                    DropdownMenuItem(value: 't0-beta', child: Text('t0-beta')),
                  ],
                  onChanged: (v) {
                    if (v != null) setState(() => _model = v);
                  },
                ),
              ],
            ),
            const SizedBox(height: 12),
            ProbabilisticBandChart(history: history, forecast: forecast),
            if (score != null) ...[
              const SizedBox(height: 12),
              Card(
                child: ExpansionTile(
                  title: Text('Buffett Score: ${score.total.toStringAsFixed(1)} / 100'),
                  subtitle: Text('Moat: ${score.moatTags.join(', ')} · Div ${score.dividendYears}a'),
                  children: [
                    ListTile(dense: true, title: const Text('Valoración'), trailing: Text('${score.valuation} / 30')),
                    ListTile(dense: true, title: const Text('Calidad'), trailing: Text('${score.quality} / 30')),
                    ListTile(dense: true, title: const Text('Moat económico'), trailing: Text('${score.moat} / 25')),
                    ListTile(dense: true, title: const Text('Crecimiento'), trailing: Text('${score.growth} / 15')),
                  ],
                ),
              ),
            ],
            const SizedBox(height: 12),
            SignalExplainabilityCard(signal: signal),
          ],
        );
      },
    );
  }
}

class _RealEstateScreen extends ConsumerStatefulWidget {
  const _RealEstateScreen();

  @override
  ConsumerState<_RealEstateScreen> createState() => _RealEstateScreenState();
}

class _RealEstateScreenState extends ConsumerState<_RealEstateScreen> {
  String _region = 'US-TX-AUSTIN-78701';
  int _horizonMonths = 12;

  @override
  Widget build(BuildContext context) {
    final client = ref.watch(bffClientProvider);
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'US-TX-AUSTIN-78701', label: Text('Austin 78701')),
                ButtonSegment(value: 'US-NY-NYC-10001', label: Text('NYC 10001')),
                ButtonSegment(value: 'ES-MD-MADRID', label: Text('Madrid (ES)')),
              ],
              selected: {_region},
              onSelectionChanged: (s) => setState(() => _region = s.first),
            ),
            SegmentedButton<int>(
              segments: const [
                ButtonSegment(value: 6, label: Text('6m')),
                ButtonSegment(value: 12, label: Text('12m')),
                ButtonSegment(value: 24, label: Text('24m')),
              ],
              selected: {_horizonMonths},
              onSelectionChanged: (s) => setState(() => _horizonMonths = s.first),
            ),
          ],
        ),
        const SizedBox(height: 12),
        FutureBuilder<Map<String, dynamic>>(
          future: client.fetchRealEstateForecast(_region, horizonMonths: _horizonMonths),
          builder: (context, snap) {
            if (!snap.hasData) return const LinearProgressIndicator();
            final d = snap.data!;
            if (d['status'] != 'ok') {
              return Card(
                child: ListTile(
                  leading: const Icon(Icons.info_outline),
                  title: Text('${d['region_name']} · Datos insuficientes'),
                  subtitle: Text('${d['reason']} (${d['disclaimer']})'),
                ),
              );
            }
            final drivers = (d['shap_drivers'] as List<dynamic>? ?? []);
            return Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('${d['region_name']} · Horizonte ${_horizonMonths}m', style: Theme.of(context).textTheme.titleMedium),
                    const SizedBox(height: 8),
                    Text('P10: \$${d['p10']} · P50: \$${d['p50']} · P90: \$${d['p90']}'),
                    Text('Probabilidad alcista: ${((d['direction_prob'] as num) * 100).toStringAsFixed(1)}%'),
                    const Divider(),
                    const Text('Drivers macro (SHAP):', style: TextStyle(fontWeight: FontWeight.bold)),
                    for (final drv in drivers)
                      ListTile(
                        dense: true,
                        title: Text('${(drv as Map)['feature']}'),
                        trailing: Text('${drv['shap_contribution_pct']}%'),
                      ),
                    Text('${d['disclaimer']} · Fuente: ${d['source']}', style: Theme.of(context).textTheme.labelSmall),
                  ],
                ),
              ),
            );
          },
        ),
      ],
    );
  }
}

class _NewsAndGeopoliticsScreen extends ConsumerWidget {
  const _NewsAndGeopoliticsScreen();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final client = ref.watch(bffClientProvider);
    return DefaultTabController(
      length: 3,
      child: Column(
        children: [
          const TabBar(
            tabs: [
              Tab(text: 'Horizon'),
              Tab(text: 'Noticias'),
              Tab(text: 'Calendario'),
            ],
          ),
          Expanded(
            child: TabBarView(
              children: [
                FutureBuilder<Map<String, dynamic>>(
                  future: client.fetchHorizonRisk(),
                  builder: (context, snap) {
                    final data = snap.data ?? {};
                    final countries = (data['countries'] as List<dynamic>? ?? []);
                    return ListView(
                      padding: const EdgeInsets.all(16),
                      children: [
                        HorizonRiskThermometer(
                          score: (data['global_index'] as num? ?? 44.2).toDouble(),
                          regime: (data['regime'] as String? ?? 'tensión'),
                        ),
                        const SizedBox(height: 8),
                        for (final c in countries)
                          ListTile(
                            title: Text('${(c as Map)['name']} (${c['code']})'),
                            subtitle: Text('Régimen: ${c['regime']}'),
                            trailing: Text('${c['score']} / 100'),
                          ),
                      ],
                    );
                  },
                ),
                FutureBuilder<List<Map<String, dynamic>>>(
                  future: client.fetchNews(),
                  builder: (context, snap) {
                    final items = snap.data ?? [];
                    return ListView.builder(
                      padding: const EdgeInsets.all(12),
                      itemCount: items.length,
                      itemBuilder: (context, i) {
                        final n = items[i];
                        return Card(
                          child: ListTile(
                            title: Text('${n['title']}'),
                            subtitle: Text('${n['ticker']} · ${n['source']}'),
                            trailing: Chip(label: Text('Imp: ${n['impact_score']}')),
                          ),
                        );
                      },
                    );
                  },
                ),
                FutureBuilder<List<Map<String, dynamic>>>(
                  future: client.fetchEconomicCalendar(),
                  builder: (context, snap) {
                    final events = snap.data ?? [];
                    return ListView.builder(
                      padding: const EdgeInsets.all(12),
                      itemCount: events.length,
                      itemBuilder: (context, i) {
                        final e = events[i];
                        return Card(
                          child: ListTile(
                            leading: const Icon(Icons.timer_outlined),
                            title: Text('${e['title']}'),
                            subtitle: Text('${e['country']} · ${e['source']} · Alimenta Chronos-3'),
                            trailing: Text('en ${e['hours_until']}h'),
                          ),
                        );
                      },
                    );
                  },
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _PortfolioScreen extends ConsumerStatefulWidget {
  const _PortfolioScreen();

  @override
  ConsumerState<_PortfolioScreen> createState() => _PortfolioScreenState();
}

class _PortfolioScreenState extends ConsumerState<_PortfolioScreen> {
  String _strategy = 'hrp';
  Map<String, dynamic>? _optResult;
  bool _optimizing = false;

  Future<void> _runOptimization(List<Map<String, dynamic>> positions, double totalVal) async {
    if (positions.length < 2) return;
    setState(() => _optimizing = true);
    final client = ref.read(bffClientProvider);
    final tickers = positions.map((p) => p['ticker'] as String).toList();
    final weights = {for (final p in positions) p['ticker'] as String: (p['weight'] as num).toDouble()};
    final res = await client.optimizePortfolio(
      tickers: tickers,
      currentWeights: weights,
      portfolioValueUsd: totalVal,
      strategy: _strategy,
    );
    if (!mounted) return;
    setState(() {
      _optResult = res;
      _optimizing = false;
    });
  }

  Future<void> _showAddPositionDialog() async {
    final tkCtrl = TextEditingController();
    final shCtrl = TextEditingController(text: '10');
    final costCtrl = TextEditingController(text: '150');
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Añadir / Actualizar Posición'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(controller: tkCtrl, decoration: const InputDecoration(labelText: 'Ticker (ej. AAPL, MSFT)')),
            TextField(controller: shCtrl, decoration: const InputDecoration(labelText: 'Acciones'), keyboardType: TextInputType.number),
            TextField(controller: costCtrl, decoration: const InputDecoration(labelText: 'Coste medio'), keyboardType: TextInputType.number),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          FilledButton(
            onPressed: () async {
              final tk = tkCtrl.text.trim().toUpperCase();
              final sh = double.tryParse(shCtrl.text) ?? 0;
              final cost = double.tryParse(costCtrl.text) ?? 0;
              if (tk.isNotEmpty && sh > 0 && cost > 0) {
                await ref.read(bffClientProvider).upsertPosition(ticker: tk, shares: sh, avgCost: cost);
                if (ctx.mounted) Navigator.pop(ctx, true);
              }
            },
            child: const Text('Guardar'),
          ),
        ],
      ),
    );
    if (saved == true && mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final client = ref.watch(bffClientProvider);
    return FutureBuilder<Map<String, dynamic>>(
      future: client.fetchPortfolioPositions(),
      builder: (context, snap) {
        if (!snap.hasData) return const Center(child: CircularProgressIndicator());
        final positions = (snap.data!['positions'] as List<dynamic>).cast<Map<String, dynamic>>();
        final summary = snap.data!['summary'] as Map<String, dynamic>;
        final totalVal = (summary['total_value'] as num).toDouble();

        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('Posiciones (${positions.length})', style: Theme.of(context).textTheme.titleMedium),
                FilledButton.tonalIcon(
                  onPressed: _showAddPositionDialog,
                  icon: const Icon(Icons.add),
                  label: const Text('Añadir'),
                ),
              ],
            ),
            const SizedBox(height: 8),
            for (final pos in positions)
              Card(
                child: ListTile(
                  title: Text('${pos['ticker']} · ${pos['name']}'),
                  subtitle: Text('${pos['shares']} acc @ ${pos['avg_cost']} · Peso ${((pos['weight'] as num) * 100).toStringAsFixed(1)}%'),
                  trailing: IconButton(
                    icon: const Icon(Icons.delete_outline),
                    onPressed: () async {
                      await client.deletePosition(pos['ticker'] as String);
                      if (mounted) setState(() {});
                    },
                  ),
                ),
              ),
            const Divider(height: 24),
            Text('Optimización skfolio & Rebalanceo', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: DropdownButtonFormField<String>(
                    value: _strategy,
                    decoration: const InputDecoration(border: OutlineInputBorder(), isDense: true, labelText: 'Estrategia'),
                    items: const [
                      DropdownMenuItem(value: 'mean_risk', child: Text('MeanRisk (Max Sharpe)')),
                      DropdownMenuItem(value: 'min_cvar', child: Text('Min CVaR')),
                      DropdownMenuItem(value: 'risk_parity', child: Text('Risk Parity')),
                      DropdownMenuItem(value: 'max_diversification', child: Text('Max Diversification')),
                      DropdownMenuItem(value: 'hrp', child: Text('HRP')),
                      DropdownMenuItem(value: 'herc', child: Text('HERC')),
                      DropdownMenuItem(value: 'nco', child: Text('NCO')),
                    ],
                    onChanged: (v) {
                      if (v != null) setState(() => _strategy = v);
                    },
                  ),
                ),
                const SizedBox(width: 8),
                FilledButton(
                  onPressed: _optimizing ? null : () => _runOptimization(positions, totalVal),
                  child: _optimizing ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Text('Optimizar'),
                ),
              ],
            ),
            if (_optResult != null) ...[
              const SizedBox(height: 12),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Pesos óptimos (${(_optResult!['optimization'] as Map)['strategy']})', style: const TextStyle(fontWeight: FontWeight.bold)),
                      const SizedBox(height: 6),
                      for (final entry in ((_optResult!['optimization'] as Map)['weights'] as Map).entries)
                        Text('${entry.key}: ${((entry.value as num) * 100).toStringAsFixed(1)}%'),
                      const Divider(),
                      Text('Rebalanceo sugerido (informativo, no es orden) · Coste est.: \$${(_optResult!['rebalance_suggestion'] as Map)['estimated_cost_usd']}'),
                      const SizedBox(height: 8),
                      OutlinedButton.icon(
                        onPressed: () async {
                          final opt = _optResult!['optimization'] as Map<String, dynamic>;
                          await client.saveScenario(
                            name: 'Escenario $_strategy',
                            strategy: _strategy,
                            weights: (opt['weights'] as Map).map((k, v) => MapEntry('$k', (v as num).toDouble())),
                            metrics: (opt['metrics'] as Map).map((k, v) => MapEntry('$k', (v as num).toDouble())),
                          );
                          if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(content: Text('Escenario guardado y listo para sincronizar en Drive AES-256.')),
                            );
                          }
                        },
                        icon: const Icon(Icons.save_alt),
                        label: const Text('Guardar escenario (Drive AES-256)'),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ],
        );
      },
    );
  }
}

class _SettingsAndLegalScreen extends ConsumerWidget {
  const _SettingsAndLegalScreen({required this.onReplayOnboarding});
  final VoidCallback onReplayOnboarding;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final locale = ref.watch(localeProvider);
    final client = ref.watch(bffClientProvider);
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        ListTile(
          leading: const Icon(Icons.cloud_done_outlined),
          title: const Text('Backup Google Drive (drive.appdata)'),
          subtitle: const Text('Scope exclusivo: $driveAppDataScope · Cifrado AES-256 · Sin impacto en cuota'),
          trailing: TextButton(
            onPressed: () async {
              final raw = await client.exportBackupJson();
              final cipher = DriveAes256Cipher(accountId: 'globalvalue-user');
              final encrypted = cipher.encryptPayload(raw);
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Backup AES-256 verificado (SHA-256: ${encrypted['sha256']!.substring(0, 12)}…)')),
                );
              }
            },
            child: const Text('Cifrar'),
          ),
        ),
        SwitchListTile(
          title: const Text('Idioma / Language (ES / EN)'),
          subtitle: Text('Actual: ${locale.languageCode.toUpperCase()}'),
          value: locale.languageCode == 'en',
          onChanged: (isEn) => ref.read(localeProvider.notifier).state = Locale(isEn ? 'en' : 'es'),
        ),
        const Divider(),
        const Padding(
          padding: EdgeInsets.symmetric(vertical: 6),
          child: Text('Estado de Fuentes de Datos (BFF)', style: TextStyle(fontWeight: FontWeight.bold)),
        ),
        FutureBuilder<List<Map<String, dynamic>>>(
          future: client.fetchSourcesStatus(),
          builder: (context, snap) {
            final sources = snap.data ?? [];
            return Column(
              children: [
                for (final s in sources.take(8))
                  ListTile(
                    dense: true,
                    leading: Icon(
                      (s['configured'] == true) ? Icons.check_circle : Icons.key_outlined,
                      color: (s['configured'] == true) ? Colors.teal : Colors.orange,
                    ),
                    title: Text('${s['name']}'),
                    subtitle: Text('${s['free_limit']}'),
                    trailing: Text((s['configured'] == true) ? 'Activa' : '${s['env_var']}'),
                  ),
              ],
            );
          },
        ),
        ListTile(
          leading: const Icon(Icons.gavel_outlined),
          title: const Text('Aviso legal y metodología probabilística'),
          subtitle: const Text(ProbabilisticGuardrail.disclaimerEs),
        ),
        Padding(
          padding: const EdgeInsets.only(top: 12),
          child: OutlinedButton(
            onPressed: onReplayOnboarding,
            child: const Text('Ver Onboarding (4 pasos)'),
          ),
        ),
      ],
    );
  }
}
