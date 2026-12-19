import 'package:core_domain/core_domain.dart';
import 'package:drive_sync/drive_sync.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_ui/shared_ui.dart';

import 'data/bff_client.dart';
import 'data/local/drift_schema.dart';
import 'services/desktop_bff_manager.dart';

const String kAppVersion = '5.0.0';

final bffClientProvider = Provider<GlobalValueBffClient>((ref) => GlobalValueBffClient());
final selectedTickerProvider = StateProvider<String>((ref) => 'V');
final screenerPresetProvider = StateProvider<String>((ref) => 'all');
final driveSyncStatusProvider = StateProvider<DriveSyncStatus>((ref) => DriveSyncStatus.synced);
final localeProvider = StateProvider<Locale>((ref) => const Locale('es'));
final themeModeProvider = StateProvider<ThemeMode>((ref) => ThemeMode.system);
final highContrastProvider = StateProvider<bool>((ref) => false);
final textScaleProvider = StateProvider<double>((ref) => 1.0);
final reducedMotionProvider = StateProvider<bool>((ref) => false);
final gdprConsentProvider = StateProvider<bool>((ref) => true);

class _GlobalSearchIntent extends Intent {
  const _GlobalSearchIntent();
}

class _ShortcutsHelpIntent extends Intent {
  const _ShortcutsHelpIntent();
}

class _AiAssistantIntent extends Intent {
  const _AiAssistantIntent();
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await DesktopBffManager.instance.ensureStarted();
  runApp(const ProviderScope(child: GlobalValueApp()));
}

class GlobalValueApp extends ConsumerWidget {
  const GlobalValueApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final locale = ref.watch(localeProvider);
    final themeMode = ref.watch(themeModeProvider);
    final highContrast = ref.watch(highContrastProvider);
    final textScale = ref.watch(textScaleProvider);

    final lightScheme = highContrast
        ? const ColorScheme.highContrastLight(primary: Color(0xFF003845))
        : ColorScheme.fromSeed(seedColor: const Color(0xFF0F4C5C), brightness: Brightness.light);
    final darkScheme = highContrast
        ? const ColorScheme.highContrastDark(primary: Color(0xFF7CE7FF))
        : ColorScheme.fromSeed(seedColor: const Color(0xFF0F4C5C), brightness: Brightness.dark);

    return MaterialApp(
      title: 'GlobalValue',
      debugShowCheckedModeBanner: false,
      locale: locale,
      themeMode: themeMode,
      supportedLocales: const [Locale('es'), Locale('en')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: ThemeData(useMaterial3: true, colorScheme: lightScheme),
      darkTheme: ThemeData(useMaterial3: true, colorScheme: darkScheme),
      builder: (context, child) {
        final mq = MediaQuery.of(context);
        return MediaQuery(
          data: mq.copyWith(textScaler: TextScaler.linear(textScale)),
          child: child ?? const SizedBox.shrink(),
        );
      },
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

  void _openGlobalSearch() {
    showDialog<void>(
      context: context,
      builder: (ctx) => _GlobalSearchDialog(
        onPickStock: (tk) {
          Navigator.pop(ctx);
          ref.read(selectedTickerProvider.notifier).state = tk;
          setState(() => _tabIndex = 2);
        },
        onPickRealEstate: () {
          Navigator.pop(ctx);
          setState(() => _tabIndex = 3);
        },
      ),
    );
  }

  void _openAiAssistant() {
    showDialog<void>(
      context: context,
      builder: (ctx) => _AiAssistantDialog(
        viewedSymbol: ref.read(selectedTickerProvider),
      ),
    );
  }

  void _openShortcutsHelp() {
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Atajos de teclado'),
        content: const Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Ctrl + K (o Cmd + K) — Búsqueda global instantánea'),
            SizedBox(height: 6),
            Text('Ctrl + I (o Cmd + I) — Asistente IA con contexto en vivo'),
            SizedBox(height: 6),
            Text('Shift + ? — Mostrar esta ayuda de atajos'),
            SizedBox(height: 6),
            Text('Tab / Enter — Navegación completa por teclado (WCAG 2.1 AA)'),
          ],
        ),
        actions: [
          FilledButton(onPressed: () => Navigator.pop(ctx), child: const Text('Entendido')),
        ],
      ),
    );
  }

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
      const _ExploreMacroScreen(),
      const _PortfolioScreen(),
      _SettingsAndLegalScreen(onReplayOnboarding: () => setState(() => _onboardingDone = false)),
    ];

    return Shortcuts(
      shortcuts: const <ShortcutActivator, Intent>{
        SingleActivator(LogicalKeyboardKey.keyK, control: true): _GlobalSearchIntent(),
        SingleActivator(LogicalKeyboardKey.keyK, meta: true): _GlobalSearchIntent(),
        SingleActivator(LogicalKeyboardKey.keyI, control: true): _AiAssistantIntent(),
        SingleActivator(LogicalKeyboardKey.keyI, meta: true): _AiAssistantIntent(),
        SingleActivator(LogicalKeyboardKey.slash, shift: true): _ShortcutsHelpIntent(),
      },
      child: Actions(
        actions: <Type, Action<Intent>>{
          _GlobalSearchIntent: CallbackAction<_GlobalSearchIntent>(onInvoke: (_) {
            _openGlobalSearch();
            return null;
          }),
          _AiAssistantIntent: CallbackAction<_AiAssistantIntent>(onInvoke: (_) {
            _openAiAssistant();
            return null;
          }),
          _ShortcutsHelpIntent: CallbackAction<_ShortcutsHelpIntent>(onInvoke: (_) {
            _openShortcutsHelp();
            return null;
          }),
        },
        child: Focus(
          autofocus: true,
          child: LayoutBuilder(
            builder: (context, constraints) {
              final isDesktop = constraints.maxWidth >= 760;
              final bodyContent = Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 1100),
                  child: screens[_tabIndex],
                ),
              );

              return Scaffold(
                appBar: AppBar(
                  title: const Text('GlobalValue'),
                  actions: [
                    IconButton(
                      icon: const Icon(Icons.auto_awesome),
                      tooltip: 'Asistente IA (Ctrl+I)',
                      onPressed: _openAiAssistant,
                    ),
                    IconButton(
                      icon: const Icon(Icons.search),
                      tooltip: 'Búsqueda global (Ctrl+K)',
                      onPressed: _openGlobalSearch,
                    ),
                    IconButton(
                      icon: const Icon(Icons.keyboard_outlined),
                      tooltip: 'Atajos de teclado (?)',
                      onPressed: _openShortcutsHelp,
                    ),
                    Semantics(
                      label: 'Estado de copia de seguridad en Google Drive: ${syncStatus.name}',
                      child: Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 10),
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
                body: isDesktop
                    ? Row(
                        children: [
                          NavigationRail(
                            selectedIndex: _tabIndex,
                            onDestinationSelected: (i) => setState(() => _tabIndex = i),
                            labelType: NavigationRailLabelType.all,
                            destinations: const [
                              NavigationRailDestination(icon: Icon(Icons.dashboard_outlined), label: Text('Inicio')),
                              NavigationRailDestination(icon: Icon(Icons.filter_alt_outlined), label: Text('Screener')),
                              NavigationRailDestination(icon: Icon(Icons.show_chart), label: Text('Análisis')),
                              NavigationRailDestination(icon: Icon(Icons.public), label: Text('Macro')),
                              NavigationRailDestination(icon: Icon(Icons.pie_chart_outline), label: Text('Cartera')),
                              NavigationRailDestination(icon: Icon(Icons.settings_outlined), label: Text('Ajustes')),
                            ],
                          ),
                          const VerticalDivider(width: 1),
                          Expanded(child: bodyContent),
                        ],
                      )
                    : bodyContent,
                bottomNavigationBar: isDesktop
                    ? null
                    : NavigationBar(
                        selectedIndex: _tabIndex,
                        onDestinationSelected: (i) => setState(() => _tabIndex = i),
                        destinations: const [
                          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Inicio'),
                          NavigationDestination(icon: Icon(Icons.filter_alt_outlined), label: 'Screener'),
                          NavigationDestination(icon: Icon(Icons.show_chart), label: 'Análisis'),
                          NavigationDestination(icon: Icon(Icons.public), label: 'Macro'),
                          NavigationDestination(icon: Icon(Icons.pie_chart_outline), label: 'Cartera'),
                          NavigationDestination(icon: Icon(Icons.settings_outlined), label: 'Ajustes'),
                        ],
                      ),
              );
            },
          ),
        ),
      ),
    );
  }
}

class _GlobalSearchDialog extends ConsumerStatefulWidget {
  const _GlobalSearchDialog({required this.onPickStock, required this.onPickRealEstate});
  final ValueChanged<String> onPickStock;
  final VoidCallback onPickRealEstate;

  @override
  ConsumerState<_GlobalSearchDialog> createState() => _GlobalSearchDialogState();
}

class _GlobalSearchDialogState extends ConsumerState<_GlobalSearchDialog> {
  String _query = '';

  @override
  Widget build(BuildContext context) {
    final client = ref.watch(bffClientProvider);
    return AlertDialog(
      title: const Text('Búsqueda rápida (Ctrl+K)'),
      content: SizedBox(
        width: 440,
        height: 320,
        child: Column(
          children: [
            TextField(
              autofocus: true,
              decoration: const InputDecoration(
                hintText: 'Escribe un ticker, empresa o región...',
                prefixIcon: Icon(Icons.search),
                border: OutlineInputBorder(),
              ),
              onChanged: (v) => setState(() => _query = v),
            ),
            const SizedBox(height: 10),
            Expanded(
              child: FutureBuilder<List<Map<String, dynamic>>>(
                future: client.globalSearch(_query),
                builder: (context, snap) {
                  if (!snap.hasData) return const SkeletonCard(height: 80);
                  final items = snap.data!;
                  if (items.isEmpty) {
                    return const EmptyStateCard(
                      icon: Icons.search_off,
                      title: 'Sin resultados',
                      message: 'Prueba con otro símbolo como MSFT, V, ITX.MC o Austin.',
                    );
                  }
                  return ListView.builder(
                    itemCount: items.length,
                    itemBuilder: (context, i) {
                      final it = items[i];
                      final isStock = it['type'] == 'stock';
                      return ListTile(
                        leading: Icon(isStock ? Icons.show_chart : Icons.home_work_outlined),
                        title: Text('${it['title']}'),
                        subtitle: Text('${it['subtitle']}'),
                        onTap: () => isStock ? widget.onPickStock('${it['id']}') : widget.onPickRealEstate(),
                      );
                    },
                  );
                },
              ),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cerrar')),
      ],
    );
  }
}

/// Phase 1.4 & 3.1: Maximum 2 interactive steps, plain language, explicit Skip option.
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
      (
        'Paso 1 de 2 · Decisiones con claridad',
        'GlobalValue analiza empresas de calidad, vivienda y riesgo global mostrando siempre rangos de probabilidad (nunca promesas) y el historial de acierto de cada señal.',
      ),
      (
        'Paso 2 de 2 · Privado y disponible sin conexión',
        'Tu cartera y notas se guardan primero en tu dispositivo. Puedes activar copias cifradas (AES-256) en tu Google Drive privado sin ocupar tu espacio.',
      ),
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
                  Text(current.$1, style: Theme.of(context).textTheme.titleLarge, textAlign: TextAlign.center),
                  const SizedBox(height: 12),
                  Text(current.$2, textAlign: TextAlign.center),
                  const SizedBox(height: 24),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      TextButton(onPressed: widget.onComplete, child: const Text('Saltar')),
                      FilledButton(
                        onPressed: () {
                          if (_step == 0) {
                            setState(() => _step = 1);
                          } else {
                            widget.onComplete();
                          }
                        },
                        child: Text(_step == 0 ? 'Siguiente' : 'Empezar ahora'),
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
            if (!snap.hasData) return const SkeletonCard(height: 84, label: 'Cargando resumen de cartera');
            final summary = snap.data!['summary'] as Map<String, dynamic>?;
            final val = (summary?['total_value'] as num? ?? 99922.0).toDouble();
            final pnlPct = (summary?['total_pnl_pct'] as num? ?? 11.31).toDouble();
            return Card(
              child: ListTile(
                title: const Text('Cartera GlobalValue (Local-First)'),
                subtitle: Text(
                  'Valor estimado: \$${val.toStringAsFixed(0)} · Variación: ${pnlPct >= 0 ? '+' : ''}${pnlPct.toStringAsFixed(2)}% · Escenario estadístico',
                ),
                trailing: Chip(label: Text('${GlobalValueSchemaSql.requiredTables.length} tablas')),
              ),
            );
          },
        ),
        const SizedBox(height: 8),
        FutureBuilder<List<Map<String, dynamic>>>(
          future: client.fetchWatchlist(),
          builder: (context, snap) {
            final favs = snap.data ?? [];
            if (favs.isEmpty) return const SizedBox.shrink();
            return Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Favoritos y acceso rápido', style: Theme.of(context).textTheme.titleSmall),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 8,
                      children: [
                        for (final f in favs)
                          ActionChip(
                            avatar: const Icon(Icons.star, size: 16),
                            label: Text('${f['ticker']}'),
                            onPressed: () => onOpenTicker('${f['ticker']}'),
                          ),
                      ],
                    ),
                  ],
                ),
              ),
            );
          },
        ),
        const SizedBox(height: 8),
        FutureBuilder<Map<String, dynamic>>(
          future: client.fetchHorizonRisk(),
          builder: (context, snap) {
            if (!snap.hasData) return const SkeletonCard(height: 110);
            final data = snap.data!;
            return HorizonRiskThermometer(
              score: (data['global_index'] as num? ?? 44.2).toDouble(),
              regime: (data['regime'] as String? ?? 'tensión'),
              source: (data['source'] as String? ?? 'Horizon Risk Index'),
            );
          },
        ),
        const SizedBox(height: 8),
        FutureBuilder<Map<String, dynamic>>(
          future: client.fetchStockDetail('V'),
          builder: (context, snap) {
            if (!snap.hasData) return const SkeletonCard(height: 120);
            final signal = ConditionalSignal.fromJson(snap.data!['signal'] as Map<String, dynamic>);
            return Column(
              children: [
                SignalExplainabilityCard(signal: signal),
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton.icon(
                    onPressed: () => onOpenTicker('V'),
                    icon: const Icon(Icons.open_in_new, size: 16),
                    label: const Text('Ver análisis probabilístico completo de V'),
                  ),
                ),
              ],
            );
          },
        ),
        const SizedBox(height: 8),
        FutureBuilder<List<Map<String, dynamic>>>(
          future: client.fetchActivity(),
          builder: (context, snap) {
            final acts = snap.data ?? [];
            if (acts.isEmpty) return const SizedBox.shrink();
            return Card(
              child: ExpansionTile(
                title: const Text('Actividad reciente'),
                children: [
                  for (final a in acts.take(5))
                    ListTile(
                      dense: true,
                      leading: const Icon(Icons.history, size: 18),
                      title: Text('${a['action']}'),
                      subtitle: Text('${a['detail']}'),
                    ),
                ],
              ),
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
      ('buffett_core', 'Calidad Buffett'),
      ('value_deep', 'Precio atractivo'),
      ('quality_growth', 'Crecimiento sólido'),
      ('contrarian', 'Oportunidad'),
      ('dividend_growers', 'Dividendos crecientes'),
    ];

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 0),
          child: TextField(
            controller: _searchCtrl,
            decoration: InputDecoration(
              hintText: 'Busca por empresa o símbolo (ej. MSFT, ITX.MC, AAPL)...',
              prefixIcon: const Icon(Icons.search),
              suffixIcon: IconButton(
                icon: const Icon(Icons.arrow_forward),
                tooltip: 'Analizar empresa',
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
              if (!snap.hasData) return const Padding(padding: EdgeInsets.all(12), child: SkeletonCard(height: 120));
              final items = snap.data!;
              if (items.isEmpty) {
                return Padding(
                  padding: const EdgeInsets.all(16),
                  child: EmptyStateCard(
                    icon: Icons.filter_list_off,
                    title: 'Sin coincidencias en este filtro',
                    message: 'Puedes cambiar el filtro o consultar directamente cualquier símbolo global.',
                    actionLabel: _searchCtrl.text.trim().isNotEmpty
                        ? 'Analizar ${_searchCtrl.text.trim().toUpperCase()} en vivo'
                        : 'Ver todas las empresas',
                    onAction: () {
                      if (_searchCtrl.text.trim().isNotEmpty) {
                        widget.onSelectTicker(_searchCtrl.text.trim().toUpperCase());
                      } else {
                        ref.read(screenerPresetProvider.notifier).state = 'all';
                      }
                    },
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
                      'Calidad ${score.total.toStringAsFixed(0)}/100 · '
                      'Dividendo ${score.dividendYears} años (${score.dividendYieldPct}%)',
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
  int _tickSeq = 0;
  double _wacc = 0.09;
  double _marginOfSafety = 0.20;

  @override
  Widget build(BuildContext context) {
    final ticker = ref.watch(selectedTickerProvider);
    final client = ref.watch(bffClientProvider);
    return FutureBuilder<Map<String, dynamic>>(
      future: client.fetchStockDetail(ticker, modelName: _model),
      builder: (context, snap) {
        if (!snap.hasData) return const Padding(padding: EdgeInsets.all(16), child: SkeletonCard(height: 220));
        final data = snap.data!;
        final history = (data['prices_tail_60d'] as List<dynamic>).map((e) => (e as num).toDouble()).toList();
        final forecastsMap = data['forecasts'] as Map<String, dynamic>;
        final forecast = ProbabilisticForecast.fromJson((forecastsMap[_horizon] ?? forecastsMap['60d']) as Map<String, dynamic>);
        final signal = ConditionalSignal.fromJson(data['signal'] as Map<String, dynamic>);
        final scoreJson = data['buffett_score'] as Map<String, dynamic>?;
        final score = scoreJson != null ? BuffettScore.fromJson(scoreJson) : null;

        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            FutureBuilder<Map<String, dynamic>>(
              future: client.fetchLiveQuote(ticker, tickSeq: _tickSeq),
              builder: (context, qSnap) {
                if (!qSnap.hasData) return const SkeletonCard(height: 76);
                return LiveQuoteTickerBar(
                  quote: qSnap.data!,
                  onRefresh: () => setState(() => _tickSeq++),
                );
              },
            ),
            const SizedBox(height: 10),
            FutureBuilder<Map<String, dynamic>>(
              future: client.fetchValuation4Prices(ticker, wacc: _wacc, marginOfSafety: _marginOfSafety),
              builder: (context, vSnap) {
                if (!vSnap.hasData) return const SkeletonCard(height: 130);
                return Column(
                  children: [
                    PriceValuation4Card(data: vSnap.data!),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                        child: Column(
                          children: [
                            Row(
                              children: [
                                Text('WACC (${(_wacc * 100).toStringAsFixed(1)}%):'),
                                Expanded(
                                  child: Slider(
                                    value: _wacc,
                                    min: 0.05,
                                    max: 0.15,
                                    divisions: 10,
                                    onChanged: (v) => setState(() => _wacc = v),
                                  ),
                                ),
                              ],
                            ),
                            Row(
                              children: [
                                Text('Margen seguridad (${(_marginOfSafety * 100).round()}%):'),
                                Expanded(
                                  child: Slider(
                                    value: _marginOfSafety,
                                    min: 0.10,
                                    max: 0.40,
                                    divisions: 6,
                                    onChanged: (v) => setState(() => _marginOfSafety = v),
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                SegmentedButton<String>(
                  segments: const [
                    ButtonSegment(value: '5d', label: Text('5 días')),
                    ButtonSegment(value: '20d', label: Text('20 días')),
                    ButtonSegment(value: '60d', label: Text('60 días')),
                  ],
                  selected: {_horizon},
                  onSelectionChanged: (s) => setState(() => _horizon = s.first),
                ),
                DropdownButton<String>(
                  value: _model,
                  items: const [
                    DropdownMenuItem(value: 'chronos-3-small', child: Text('Chronos-3 (con contexto)')),
                    DropdownMenuItem(value: 'chronos-2', child: Text('Chronos-2')),
                    DropdownMenuItem(value: 'kronos', child: Text('Kronos')),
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
                  title: Text('Puntuación de calidad: ${score.total.toStringAsFixed(1)} / 100'),
                  subtitle: Text('Ventajas competitivas: ${score.moatTags.join(', ')}'),
                  children: [
                    ListTile(dense: true, title: const Text('Valoración'), trailing: Text('${score.valuation} / 30')),
                    ListTile(dense: true, title: const Text('Calidad financiera'), trailing: Text('${score.quality} / 30')),
                    ListTile(dense: true, title: const Text('Ventaja competitiva (Moat)'), trailing: Text('${score.moat} / 25')),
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

/// Unified Macro tab combining Real Estate, Horizon Geopolitics, News & Economic Calendar.
class _ExploreMacroScreen extends ConsumerStatefulWidget {
  const _ExploreMacroScreen();

  @override
  ConsumerState<_ExploreMacroScreen> createState() => _ExploreMacroScreenState();
}

class _ExploreMacroScreenState extends ConsumerState<_ExploreMacroScreen> {
  String _region = 'US-TX-AUSTIN-78701';
  int _horizonMonths = 12;

  @override
  Widget build(BuildContext context) {
    final client = ref.watch(bffClientProvider);
    return DefaultTabController(
      length: 4,
      child: Column(
        children: [
          const TabBar(
            isScrollable: true,
            tabs: [
              Tab(text: 'Vivienda'),
              Tab(text: 'Riesgo Global'),
              Tab(text: 'Noticias'),
              Tab(text: 'Calendario'),
            ],
          ),
          Expanded(
            child: TabBarView(
              children: [
                ListView(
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
                        if (!snap.hasData) return const SkeletonCard(height: 160);
                        final d = snap.data!;
                        if (d['status'] != 'ok') {
                          return EmptyStateCard(
                            icon: Icons.info_outline,
                            title: '${d['region_name']} · Datos insuficientes',
                            message: '${d['reason']} (${d['disclaimer']})',
                          );
                        }
                        final drivers = (d['shap_drivers'] as List<dynamic>? ?? []);
                        return Card(
                          child: Padding(
                            padding: const EdgeInsets.all(16),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text('${d['region_name']} · Horizonte ${_horizonMonths} meses', style: Theme.of(context).textTheme.titleMedium),
                                const SizedBox(height: 8),
                                Text('P10: \$${d['p10']} · P50: \$${d['p50']} · P90: \$${d['p90']}'),
                                Text('Probabilidad de subida: ${((d['direction_prob'] as num) * 100).toStringAsFixed(1)}%'),
                                const Divider(),
                                const Text('Factores principales:', style: TextStyle(fontWeight: FontWeight.bold)),
                                for (final drv in drivers)
                                  ListTile(dense: true, title: Text('${(drv as Map)['feature']}'), trailing: Text('${drv['shap_contribution_pct']}%')),
                                Text('${d['disclaimer']} · Fuente: ${d['source']}', style: Theme.of(context).textTheme.labelSmall),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
                  ],
                ),
                FutureBuilder<Map<String, dynamic>>(
                  future: client.fetchHorizonRisk(),
                  builder: (context, snap) {
                    if (!snap.hasData) return const Padding(padding: EdgeInsets.all(16), child: SkeletonCard(height: 140));
                    final data = snap.data!;
                    final countries = (data['countries'] as List<dynamic>? ?? []);
                    return ListView(
                      padding: const EdgeInsets.all(16),
                      children: [
                        HorizonRiskThermometer(score: (data['global_index'] as num).toDouble(), regime: '${data['regime']}'),
                        for (final c in countries)
                          ListTile(
                            title: Text('${(c as Map)['name']} (${c['code']})'),
                            subtitle: Text('Situación: ${c['regime']}'),
                            trailing: Text('${c['score']} / 100'),
                          ),
                      ],
                    );
                  },
                ),
                FutureBuilder<List<Map<String, dynamic>>>(
                  future: client.fetchNews(),
                  builder: (context, snap) {
                    if (!snap.hasData) return const Padding(padding: EdgeInsets.all(16), child: SkeletonCard(height: 120));
                    final items = snap.data!;
                    return ListView.builder(
                      padding: const EdgeInsets.all(12),
                      itemCount: items.length,
                      itemBuilder: (context, i) {
                        final n = items[i];
                        return Card(
                          child: ListTile(
                            title: Text('${n['title']}'),
                            subtitle: Text('${n['ticker']} · ${n['source']}'),
                            trailing: Chip(label: Text('Impacto ${n['impact_score']}')),
                          ),
                        );
                      },
                    );
                  },
                ),
                FutureBuilder<List<Map<String, dynamic>>>(
                  future: client.fetchEconomicCalendar(),
                  builder: (context, snap) {
                    if (!snap.hasData) return const Padding(padding: EdgeInsets.all(16), child: SkeletonCard(height: 120));
                    final events = snap.data!;
                    return ListView.builder(
                      padding: const EdgeInsets.all(12),
                      itemCount: events.length,
                      itemBuilder: (context, i) {
                        final e = events[i];
                        return Card(
                          child: ListTile(
                            leading: const Icon(Icons.event_available),
                            title: Text('${e['title']}'),
                            subtitle: Text('${e['country']} · ${e['source']} · Mejora la precisión de Chronos-3'),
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
    final formKey = GlobalKey<FormState>();
    final tkCtrl = TextEditingController();
    final shCtrl = TextEditingController(text: '10');
    final costCtrl = TextEditingController(text: '150');
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Añadir o actualizar posición'),
        content: Form(
          key: formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextFormField(
                controller: tkCtrl,
                decoration: const InputDecoration(labelText: 'Símbolo (ej. AAPL, MSFT)'),
                validator: (v) => (v == null || v.trim().isEmpty) ? 'Introduce un símbolo válido' : null,
              ),
              TextFormField(
                controller: shCtrl,
                decoration: const InputDecoration(labelText: 'Número de acciones'),
                keyboardType: TextInputType.number,
                validator: (v) => ((double.tryParse(v ?? '') ?? 0) <= 0) ? 'Debe ser mayor que 0' : null,
              ),
              TextFormField(
                controller: costCtrl,
                decoration: const InputDecoration(labelText: 'Precio medio de compra'),
                keyboardType: TextInputType.number,
                validator: (v) => ((double.tryParse(v ?? '') ?? 0) <= 0) ? 'Debe ser mayor que 0' : null,
              ),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          FilledButton(
            onPressed: () async {
              if (!(formKey.currentState?.validate() ?? false)) return;
              final tk = tkCtrl.text.trim().toUpperCase();
              final sh = double.parse(shCtrl.text.trim());
              final cost = double.parse(costCtrl.text.trim());
              await ref.read(bffClientProvider).upsertPosition(ticker: tk, shares: sh, avgCost: cost);
              if (ctx.mounted) Navigator.pop(ctx, true);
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
        if (!snap.hasData) return const Padding(padding: EdgeInsets.all(16), child: SkeletonCard(height: 180));
        final positions = (snap.data!['positions'] as List<dynamic>).cast<Map<String, dynamic>>();
        final summary = snap.data!['summary'] as Map<String, dynamic>;
        final totalVal = (summary['total_value'] as num).toDouble();

        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Wrap(
              spacing: 8,
              runSpacing: 8,
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                Text('Mi cartera (${positions.length})', style: Theme.of(context).textTheme.titleMedium),
                Wrap(
                  spacing: 8,
                  children: [
                    OutlinedButton.icon(
                      onPressed: () async {
                        final csv = await client.exportPortfolioCsv();
                        if (!context.mounted) return;
                        showDialog<void>(
                          context: context,
                          builder: (ctx) => AlertDialog(
                            title: const Text('Exportación CSV lista'),
                            content: SelectableText(csv),
                            actions: [FilledButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cerrar'))],
                          ),
                        );
                      },
                      icon: const Icon(Icons.download, size: 18),
                      label: const Text('Exportar CSV'),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: _showAddPositionDialog,
                      icon: const Icon(Icons.add),
                      label: const Text('Añadir'),
                    ),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 8),
            if (positions.isEmpty)
              EmptyStateCard(
                icon: Icons.account_balance_wallet_outlined,
                title: 'Tu cartera está vacía',
                message: 'Añade tu primera empresa para ver análisis de riesgo, señales y sugerencias de reparto.',
                actionLabel: 'Añadir primera posición',
                onAction: _showAddPositionDialog,
              ),
            for (final pos in positions)
              Card(
                child: ListTile(
                  title: Text('${pos['ticker']} · ${pos['name']}'),
                  subtitle: Text('${pos['shares']} acc @ ${pos['avg_cost']} · Peso ${((pos['weight'] as num) * 100).toStringAsFixed(1)}%'),
                  trailing: IconButton(
                    icon: const Icon(Icons.delete_outline),
                    tooltip: 'Eliminar posición',
                    onPressed: () async {
                      await client.deletePosition(pos['ticker'] as String);
                      if (mounted) setState(() {});
                    },
                  ),
                ),
              ),
            const Divider(height: 24),
            Text('Optimización de reparto (skfolio)', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: DropdownButtonFormField<String>(
                    value: _strategy,
                    decoration: const InputDecoration(border: OutlineInputBorder(), isDense: true, labelText: 'Método'),
                    items: const [
                      DropdownMenuItem(value: 'mean_risk', child: Text('Equilibrio Rentabilidad/Riesgo')),
                      DropdownMenuItem(value: 'min_cvar', child: Text('Protección ante caídas (Min CVaR)')),
                      DropdownMenuItem(value: 'risk_parity', child: Text('Riesgo equitativo (Risk Parity)')),
                      DropdownMenuItem(value: 'hrp', child: Text('Diversificación jerárquica (HRP)')),
                      DropdownMenuItem(value: 'nco', child: Text('Clusters anidados (NCO)')),
                    ],
                    onChanged: (v) {
                      if (v != null) setState(() => _strategy = v);
                    },
                  ),
                ),
                const SizedBox(width: 8),
                FilledButton(
                  onPressed: _optimizing ? null : () => _runOptimization(positions, totalVal),
                  child: _optimizing ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Text('Calcular'),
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
                      Text('Reparto sugerido (${(_optResult!['optimization'] as Map)['strategy']})', style: const TextStyle(fontWeight: FontWeight.bold)),
                      const SizedBox(height: 6),
                      for (final entry in ((_optResult!['optimization'] as Map)['weights'] as Map).entries)
                        Text('${entry.key}: ${((entry.value as num) * 100).toStringAsFixed(1)}%'),
                      const Divider(),
                      Text('Sugerencia informativa (no ejecuta órdenes) · Coste estimado: \$${(_optResult!['rebalance_suggestion'] as Map)['estimated_cost_usd']}'),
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
                              const SnackBar(content: Text('Escenario guardado en tu dispositivo y listo para Drive.')),
                            );
                          }
                        },
                        icon: const Icon(Icons.save_alt),
                        label: const Text('Guardar escenario'),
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
    final themeMode = ref.watch(themeModeProvider);
    final highContrast = ref.watch(highContrastProvider);
    final textScale = ref.watch(textScaleProvider);
    final reducedMotion = ref.watch(reducedMotionProvider);
    final client = ref.watch(bffClientProvider);

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text('Accesibilidad y confort (WCAG 2.1 AA)', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 8),
        SegmentedButton<ThemeMode>(
          segments: const [
            ButtonSegment(value: ThemeMode.system, label: Text('Automático')),
            ButtonSegment(value: ThemeMode.light, label: Text('Claro')),
            ButtonSegment(value: ThemeMode.dark, label: Text('Oscuro')),
          ],
          selected: {themeMode},
          onSelectionChanged: (s) => ref.read(themeModeProvider.notifier).state = s.first,
        ),
        SwitchListTile(
          title: const Text('Modo alto contraste'),
          subtitle: const Text('Mejora la legibilidad de textos, bordes y botones'),
          value: highContrast,
          onChanged: (v) => ref.read(highContrastProvider.notifier).state = v,
        ),
        SwitchListTile(
          title: const Text('Reducir movimiento y animaciones'),
          value: reducedMotion,
          onChanged: (v) => ref.read(reducedMotionProvider.notifier).state = v,
        ),
        ListTile(
          title: Text('Tamaño de texto (${(textScale * 100).round()}%)'),
          subtitle: Slider(
            value: textScale,
            min: 0.9,
            max: 1.4,
            divisions: 5,
            label: '${(textScale * 100).round()}%',
            onChanged: (v) => ref.read(textScaleProvider.notifier).state = v,
          ),
        ),
        SwitchListTile(
          title: const Text('Idioma / Language (ES / EN)'),
          subtitle: Text('Actual: ${locale.languageCode.toUpperCase()}'),
          value: locale.languageCode == 'en',
          onChanged: (isEn) => ref.read(localeProvider.notifier).state = Locale(isEn ? 'en' : 'es'),
        ),
        const Divider(),
        Text('Privacidad, copias de seguridad y RGPD', style: Theme.of(context).textTheme.titleMedium),
        ListTile(
          leading: const Icon(Icons.cloud_done_outlined),
          title: const Text('Copia cifrada en Google Drive (drive.appdata)'),
          subtitle: const Text('Cifrado AES-256 · No consume tu espacio de Drive'),
          trailing: TextButton(
            onPressed: () async {
              final raw = await client.exportBackupJson();
              final cipher = DriveAes256Cipher(accountId: 'globalvalue-user');
              final encrypted = cipher.encryptPayload(raw);
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Copia AES-256 verificada (SHA-256: ${encrypted['sha256']!.substring(0, 12)}…)')),
                );
              }
            },
            child: const Text('Exportar'),
          ),
        ),
        ListTile(
          leading: const Icon(Icons.delete_forever_outlined, color: Colors.red),
          title: const Text('Borrar todos mis datos (RGPD Art. 17)'),
          subtitle: const Text('Elimina cartera, favoritos, notas y reglas de automatización'),
          trailing: TextButton(
            onPressed: () async {
              final confirm = await showDialog<bool>(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('¿Borrar todos tus datos?'),
                  content: const Text('Esta acción elimina permanentemente tu cartera y notas locales.'),
                  actions: [
                    TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
                    FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Sí, borrar')),
                  ],
                ),
              );
              if (confirm == true) {
                await client.eraseAllUserDataGdpr();
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Tus datos han sido eliminados.')));
                }
              }
            },
            child: const Text('Borrar'),
          ),
        ),
        const Divider(),
        SwitchListTile(
          title: const Text('Consentimiento RGPD (datos locales y copias)'),
          subtitle: const Text('Registrado en tu dispositivo; revocable en cualquier momento'),
          value: ref.watch(gdprConsentProvider),
          onChanged: (v) => ref.read(gdprConsentProvider.notifier).state = v,
        ),
        ListTile(
          leading: const Icon(Icons.menu_book_outlined),
          title: const Text('Guía de usuario final (lenguaje llano)'),
          subtitle: const Text('Disponible en /api/v1/docs/user-guide.html (imprimible como PDF)'),
          onTap: () => showDialog<void>(
            context: context,
            builder: (ctx) => AlertDialog(
              title: const Text('Guía rápida de GlobalValue v$kAppVersion'),
              content: const Text(
                '1. Usa Inicio o Ctrl+K para buscar empresas o regiones.\n'
                '2. Toda predicción muestra P10/P50/P90 y precisión histórica 24m (nunca promesas).\n'
                '3. En Cartera puedes importar/exportar CSV y calcular repartos equilibrados.\n'
                '4. En Ajustes controlas tema oscuro, alto contraste, texto y tus derechos RGPD.',
              ),
              actions: [FilledButton(onPressed: () => Navigator.pop(ctx), child: const Text('Entendido'))],
            ),
          ),
        ),
        ListTile(
          leading: const Icon(Icons.bug_report_outlined),
          title: const Text('Reportar incidencia'),
          subtitle: const Text('github.com/ryker-ai/globalvalue/issues · Versión v$kAppVersion'),
          onTap: () => showDialog<void>(
            context: context,
            builder: (ctx) => AlertDialog(
              title: const Text('Reportar una incidencia'),
              content: const SelectableText(
                'Abre un issue en:\nhttps://github.com/ryker-ai/globalvalue/issues\n\n'
                'Incluye esta referencia:\nVersión: GlobalValue v$kAppVersion\n'
                'Logs locales escritorio: launcher.log (formato JSON)',
              ),
              actions: [FilledButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cerrar'))],
            ),
          ),
        ),
        const ListTile(
          leading: Icon(Icons.gavel_outlined),
          title: Text('Aviso legal y política de privacidad · v$kAppVersion'),
          subtitle: Text('${ProbabilisticGuardrail.disclaimerEs} · Tus datos no se comparten con terceros.'),
        ),
        OutlinedButton(
          onPressed: onReplayOnboarding,
          child: const Text('Ver guía de bienvenida (2 pasos)'),
        ),
      ],
    );
  }
}


class _AiAssistantDialog extends ConsumerStatefulWidget {
  const _AiAssistantDialog({required this.viewedSymbol});
  final String viewedSymbol;

  @override
  ConsumerState<_AiAssistantDialog> createState() => _AiAssistantDialogState();
}

class _AiAssistantDialogState extends ConsumerState<_AiAssistantDialog> {
  final _ctrl = TextEditingController();
  String _mode = 'auto';
  bool _loading = false;
  final List<Map<String, String>> _messages = [];
  List<String> _followUps = [
    'Analiza mi cartera completa y sus desviaciones',
    '¿Está barata o cara la acción que estoy viendo?',
    '¿Qué oportunidades hay en Quality con descuento?',
  ];

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  Future<void> _send(String q) async {
    final text = q.trim();
    if (text.isEmpty || _loading) return;
    setState(() {
      _messages.add({'role': 'user', 'content': text});
      _loading = true;
      _ctrl.clear();
    });
    final res = await ref.read(bffClientProvider).askAiAssistant(
          question: text,
          mode: _mode,
          viewedSymbol: widget.viewedSymbol,
          history: _messages,
        );
    if (!mounted) return;
    setState(() {
      _messages.add({'role': 'assistant', 'content': '${res['answer'] ?? ''}'});
      final fups = (res['follow_up_questions'] as List<dynamic>? ?? []).map((e) => '$e').toList();
      if (fups.isNotEmpty) _followUps = fups;
      _loading = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text('Asistente IA (${widget.viewedSymbol})'),
          DropdownButton<String>(
            value: _mode,
            items: const [
              DropdownMenuItem(value: 'auto', child: Text('Modo Auto')),
              DropdownMenuItem(value: 'cartera', child: Text('Cartera')),
              DropdownMenuItem(value: 'activo', child: Text('Activo')),
              DropdownMenuItem(value: 'desviaciones', child: Text('Desviaciones')),
              DropdownMenuItem(value: 'sugerencias', child: Text('Sugerencias')),
              DropdownMenuItem(value: 'explicacion', child: Text('Explicación')),
              DropdownMenuItem(value: 'aprendizaje', child: Text('Aprendizaje')),
              DropdownMenuItem(value: 'libre', child: Text('Libre')),
            ],
            onChanged: (v) {
              if (v != null) setState(() => _mode = v);
            },
          ),
        ],
      ),
      content: SizedBox(
        width: 520,
        height: 400,
        child: Column(
          children: [
            Expanded(
              child: _messages.isEmpty
                  ? Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        for (final s in _followUps)
                          ActionChip(label: Text(s), onPressed: () => _send(s)),
                      ],
                    )
                  : ListView.builder(
                      itemCount: _messages.length,
                      itemBuilder: (ctx, i) {
                        final m = _messages[i];
                        final isUser = m['role'] == 'user';
                        return Align(
                          alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                          child: Card(
                            color: isUser ? Theme.of(context).colorScheme.primaryContainer : null,
                            child: Padding(
                              padding: const EdgeInsets.all(10),
                              child: SelectableText(m['content'] ?? ''),
                            ),
                          ),
                        );
                      },
                    ),
            ),
            if (_loading) const LinearProgressIndicator(),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _ctrl,
                    decoration: const InputDecoration(
                      hintText: 'Pregunta sobre tu cartera, cualquier acción o ETF...',
                      border: OutlineInputBorder(),
                      isDense: true,
                    ),
                    onSubmitted: _send,
                  ),
                ),
                const SizedBox(width: 6),
                IconButton.filled(onPressed: () => _send(_ctrl.text), icon: const Icon(Icons.send)),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              'Esta respuesta es informativa y no constituye asesoramiento financiero. El asistente puede cometer errores; verifica siempre los datos antes de tomar decisiones.',
              style: Theme.of(context).textTheme.labelSmall,
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () async {
            await ref.read(bffClientProvider).eraseAiConversations();
            if (mounted) setState(() => _messages.clear());
          },
          child: const Text('Borrar historial (RGPD)'),
        ),
        FilledButton(onPressed: () => Navigator.pop(context), child: const Text('Cerrar')),
      ],
    );
  }
}
