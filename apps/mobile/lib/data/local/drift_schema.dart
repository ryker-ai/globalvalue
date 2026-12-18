/// Section 3.2: Drift (SQLite + SQLCipher) schema definition covering all 20 required tables.
///
/// Tables:
/// stocks, fundamentals, buffett_scores, moat_tags, dividend_history, prices_daily,
/// predictions, backtest_metrics, news, news_entities, portfolio_positions,
/// portfolio_optimizations, signals, real_estate_regions, real_estate_predictions,
/// watchlist, data_freshness, drive_sync_state, geopolitical_risk_daily,
/// economic_calendar_events.
class GlobalValueSchemaSql {
  static const int schemaVersion = 1;

  static const List<String> requiredTables = [
    'stocks',
    'fundamentals',
    'buffett_scores',
    'moat_tags',
    'dividend_history',
    'prices_daily',
    'predictions',
    'backtest_metrics',
    'news',
    'news_entities',
    'portfolio_positions',
    'portfolio_optimizations',
    'signals',
    'real_estate_regions',
    'real_estate_predictions',
    'watchlist',
    'data_freshness',
    'drive_sync_state',
    'geopolitical_risk_daily',
    'economic_calendar_events',
  ];

  static const List<String> createTableStatements = [
    '''CREATE TABLE IF NOT EXISTS stocks (
      ticker TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      exchange TEXT NOT NULL,
      country TEXT NOT NULL,
      sector TEXT NOT NULL,
      currency TEXT NOT NULL,
      price REAL NOT NULL,
      market_cap_usd_m REAL NOT NULL,
      updated_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS fundamentals (
      ticker TEXT PRIMARY KEY,
      pe_ratio REAL,
      fcf_yield_pct REAL,
      ev_ebitda REAL,
      roe_pct REAL,
      roic_pct REAL,
      debt_to_equity REAL,
      operating_margin_pct REAL,
      revenue_cagr_5y_pct REAL,
      eps_cagr_5y_pct REAL,
      source TEXT NOT NULL,
      fetched_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS buffett_scores (
      ticker TEXT PRIMARY KEY,
      total REAL NOT NULL,
      valuation REAL NOT NULL,
      quality REAL NOT NULL,
      moat REAL NOT NULL,
      growth REAL NOT NULL,
      details_json TEXT NOT NULL,
      computed_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS moat_tags (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      ticker TEXT NOT NULL,
      tag TEXT NOT NULL,
      confidence REAL NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS dividend_history (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      ticker TEXT NOT NULL,
      consecutive_years INTEGER NOT NULL,
      ttm_yield_pct REAL NOT NULL,
      payout_ratio_pct REAL NOT NULL,
      dps_growth_3y_pct REAL NOT NULL,
      dps_growth_5y_pct REAL NOT NULL,
      chowder_number REAL NOT NULL,
      sustainable INTEGER NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS prices_daily (
      ticker TEXT NOT NULL,
      trade_date TEXT NOT NULL,
      open REAL,
      high REAL,
      low REAL,
      close REAL NOT NULL,
      volume REAL,
      PRIMARY KEY (ticker, trade_date)
    );''',
    '''CREATE TABLE IF NOT EXISTS predictions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      ticker TEXT NOT NULL,
      horizon_days INTEGER NOT NULL,
      status TEXT NOT NULL,
      p10 REAL,
      p50 REAL,
      p90 REAL,
      direction_prob REAL,
      volatility REAL,
      max_drawdown REAL,
      model_version TEXT NOT NULL,
      calibration_coverage REAL,
      conformal_calibrated INTEGER NOT NULL DEFAULT 0,
      generated_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS backtest_metrics (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      ticker TEXT NOT NULL,
      horizon_days INTEGER NOT NULL,
      mae REAL NOT NULL,
      mape REAL NOT NULL,
      rmse REAL NOT NULL,
      interval_coverage REAL NOT NULL,
      sample_count INTEGER NOT NULL,
      evaluated_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS news (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      simhash TEXT UNIQUE NOT NULL,
      title TEXT NOT NULL,
      url TEXT,
      source TEXT NOT NULL,
      sentiment REAL NOT NULL,
      relevance REAL NOT NULL,
      impact_score REAL NOT NULL,
      published_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS news_entities (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      news_id INTEGER NOT NULL,
      entity_type TEXT NOT NULL,
      entity_value TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS portfolio_positions (
      ticker TEXT PRIMARY KEY,
      shares REAL NOT NULL,
      avg_cost REAL NOT NULL,
      currency TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS portfolio_optimizations (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      strategy TEXT NOT NULL,
      weights_json TEXT NOT NULL,
      metrics_json TEXT NOT NULL,
      created_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS signals (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      ticker TEXT NOT NULL,
      signal_type TEXT NOT NULL,
      label TEXT NOT NULL,
      historical_hit_rate REAL NOT NULL,
      low_reliability INTEGER NOT NULL,
      conditions_json TEXT NOT NULL,
      evaluated_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS real_estate_regions (
      region_code TEXT PRIMARY KEY,
      country TEXT NOT NULL,
      state TEXT,
      metro TEXT,
      zip TEXT,
      name TEXT NOT NULL,
      source TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS real_estate_predictions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      region_code TEXT NOT NULL,
      horizon_months INTEGER NOT NULL,
      status TEXT NOT NULL,
      p10 REAL,
      p50 REAL,
      p90 REAL,
      direction_prob REAL,
      shap_drivers_json TEXT,
      generated_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS watchlist (
      ticker TEXT PRIMARY KEY,
      added_at TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS data_freshness (
      cache_key TEXT PRIMARY KEY,
      source TEXT NOT NULL,
      fetched_at TEXT NOT NULL,
      ttl_seconds INTEGER NOT NULL,
      is_delayed INTEGER NOT NULL DEFAULT 0,
      status TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS drive_sync_state (
      file_name TEXT PRIMARY KEY,
      sha256_digest TEXT NOT NULL,
      last_modified_utc TEXT NOT NULL,
      status TEXT NOT NULL
    );''',
    '''CREATE TABLE IF NOT EXISTS geopolitical_risk_daily (
      country_code TEXT NOT NULL,
      risk_date TEXT NOT NULL,
      score REAL NOT NULL,
      regime TEXT NOT NULL,
      top_domain TEXT,
      PRIMARY KEY (country_code, risk_date)
    );''',
    '''CREATE TABLE IF NOT EXISTS economic_calendar_events (
      id TEXT PRIMARY KEY,
      country TEXT NOT NULL,
      title TEXT NOT NULL,
      impact TEXT NOT NULL,
      scheduled_at TEXT NOT NULL,
      source TEXT NOT NULL
    );''',
  ];
}
