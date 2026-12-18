"""GlobalValue v3.0 Global Asset Catalog & Classification Engine (Bloque 2).

Covers all 11 asset classes and 22 countries with rich GICS, style, factor,
risk, liquidity, thematic, and ETF-specific (NAV, TER, AUM, replication,
distribution, domicile, issuer) metadata.
"""

from __future__ import annotations

from typing import Any, Optional

ASSET_TYPES: list[dict[str, str]] = [
    {"id": "acciones", "label": "Acciones", "icon": "trending_up"},
    {"id": "etfs", "label": "ETFs", "icon": "layers"},
    {"id": "fondos_indexados", "label": "Fondos indexados", "icon": "account_balance"},
    {"id": "bonos", "label": "Bonos", "icon": "receipt_long"},
    {"id": "materias_primas", "label": "Materias primas", "icon": "oil_barrel"},
    {"id": "divisas", "label": "Divisas", "icon": "currency_exchange"},
    {"id": "criptoactivos", "label": "Criptoactivos", "icon": "currency_bitcoin"},
    {"id": "reits", "label": "REITs", "icon": "apartment"},
    {"id": "fondos_inversion", "label": "Fondos de inversión", "icon": "pie_chart"},
    {"id": "planes_pensiones", "label": "Planes de pensiones", "icon": "elderly"},
    {"id": "derivados", "label": "Derivados", "icon": "candlestick_chart"},
]

GLOBAL_ASSET_CATALOG: list[dict[str, Any]] = [
    # --- ACCIONES (22 países representados en todo el catálogo) ---
    {
        "ticker": "MSFT", "isin": "US5949181045", "name": "Microsoft Corp", "asset_type": "acciones",
        "country": "US", "country_name": "Estados Unidos", "region": "Norteamérica", "economic_bloc": "USMCA",
        "exchange": "NASDAQ", "sector_gics": "Tecnología", "subsector": "Software", "industry": "Sistemas y Nube",
        "market_cap_tier": "mega", "market_cap_usd_m": 3290000, "style": "quality", "factor": "calidad",
        "currency": "USD", "functional_currency": "USD", "price": 439.20, "avg_price_3y": 378.50,
        "eps": 13.85, "bvps": 39.20, "fcf_per_share": 11.40, "dps": 3.32, "dividend_yield_pct": 0.76,
        "pe_ratio": 31.7, "sector_pe": 28.0, "pb_ratio": 11.2, "ev_ebitda": 21.5, "peg_ratio": 1.85,
        "roe_pct": 36.5, "roic_pct": 28.4, "debt_to_equity": 0.28, "operating_margin_pct": 44.6,
        "revenue_cagr_5y_pct": 14.2, "eps_cagr_5y_pct": 17.5, "beta": 0.92, "volatility_pct": 21.4,
        "max_drawdown_pct": -28.0, "liquidity_tier": "alta", "themes": ["IA", "Nube"], "index_membership": ["S&P 500", "NASDAQ 100"],
        "quality_score": 92.0, "momentum_score": 78.0, "dividend_years": 22, "payout_ratio_pct": 24.8,
    },
    {
        "ticker": "V", "isin": "US92826C8394", "name": "Visa Inc.", "asset_type": "acciones",
        "country": "US", "country_name": "Estados Unidos", "region": "Norteamérica", "economic_bloc": "USMCA",
        "exchange": "NYSE", "sector_gics": "Finanzas", "subsector": "Pagos", "industry": "Redes de pago",
        "market_cap_tier": "mega", "market_cap_usd_m": 625000, "style": "quality", "factor": "calidad",
        "currency": "USD", "functional_currency": "USD", "price": 312.60, "avg_price_3y": 268.00,
        "eps": 11.20, "bvps": 20.40, "fcf_per_share": 10.60, "dps": 2.36, "dividend_yield_pct": 0.78,
        "pe_ratio": 27.9, "sector_pe": 18.0, "pb_ratio": 15.3, "ev_ebitda": 19.8, "peg_ratio": 1.75,
        "roe_pct": 49.0, "roic_pct": 33.0, "debt_to_equity": 0.52, "operating_margin_pct": 67.0,
        "revenue_cagr_5y_pct": 11.4, "eps_cagr_5y_pct": 14.8, "beta": 0.88, "volatility_pct": 19.2,
        "max_drawdown_pct": -24.5, "liquidity_tier": "alta", "themes": ["Pagos digitales"], "index_membership": ["S&P 500", "Dow Jones"],
        "quality_score": 94.0, "momentum_score": 81.0, "dividend_years": 16, "payout_ratio_pct": 21.5,
    },
    {
        "ticker": "ITX.MC", "isin": "ES0148396007", "name": "Inditex S.A.", "asset_type": "acciones",
        "country": "ES", "country_name": "España", "region": "Europa", "economic_bloc": "UE",
        "exchange": "BME", "sector_gics": "Consumo discrecional", "subsector": "Textil", "industry": "Moda global",
        "market_cap_tier": "large", "market_cap_usd_m": 172000, "style": "quality", "factor": "calidad",
        "currency": "EUR", "functional_currency": "EUR", "price": 51.40, "avg_price_3y": 39.80,
        "eps": 2.08, "bvps": 6.45, "fcf_per_share": 2.20, "dps": 1.67, "dividend_yield_pct": 3.25,
        "pe_ratio": 24.7, "sector_pe": 20.5, "pb_ratio": 7.9, "ev_ebitda": 13.4, "peg_ratio": 1.65,
        "roe_pct": 31.2, "roic_pct": 26.1, "debt_to_equity": 0.22, "operating_margin_pct": 19.4,
        "revenue_cagr_5y_pct": 8.9, "eps_cagr_5y_pct": 12.1, "beta": 0.95, "volatility_pct": 22.1,
        "max_drawdown_pct": -31.0, "liquidity_tier": "alta", "themes": ["Consumo"], "index_membership": ["IBEX 35", "Euro Stoxx 50"],
        "quality_score": 88.0, "momentum_score": 76.0, "dividend_years": 11, "payout_ratio_pct": 56.0,
    },
    {
        "ticker": "SAP.DE", "isin": "DE0007164600", "name": "SAP SE", "asset_type": "acciones",
        "country": "DE", "country_name": "Alemania", "region": "Europa", "economic_bloc": "UE",
        "exchange": "XETRA", "sector_gics": "Tecnología", "subsector": "Software", "industry": "ERP Empresarial",
        "market_cap_tier": "mega", "market_cap_usd_m": 295000, "style": "growth", "factor": "calidad",
        "currency": "EUR", "functional_currency": "EUR", "price": 236.50, "avg_price_3y": 172.00,
        "eps": 5.80, "bvps": 37.50, "fcf_per_share": 6.90, "dps": 2.20, "dividend_yield_pct": 0.93,
        "pe_ratio": 40.7, "sector_pe": 28.0, "pb_ratio": 6.3, "ev_ebitda": 24.0, "peg_ratio": 2.1,
        "roe_pct": 16.5, "roic_pct": 14.8, "debt_to_equity": 0.25, "operating_margin_pct": 22.5,
        "revenue_cagr_5y_pct": 8.2, "eps_cagr_5y_pct": 13.5, "beta": 0.96, "volatility_pct": 23.0,
        "max_drawdown_pct": -29.0, "liquidity_tier": "alta", "themes": ["IA", "Nube"], "index_membership": ["DAX 40", "Euro Stoxx 50"],
        "quality_score": 84.0, "momentum_score": 85.0, "dividend_years": 15, "payout_ratio_pct": 38.0,
    },
    {
        "ticker": "MC.PA", "isin": "FR0000121014", "name": "LVMH Moët Hennessy", "asset_type": "acciones",
        "country": "FR", "country_name": "Francia", "region": "Europa", "economic_bloc": "UE",
        "exchange": "EURONEXT", "sector_gics": "Consumo discrecional", "subsector": "Lujo", "industry": "Bienes de lujo",
        "market_cap_tier": "mega", "market_cap_usd_m": 345000, "style": "quality", "factor": "calidad",
        "currency": "EUR", "functional_currency": "EUR", "price": 635.00, "avg_price_3y": 720.00,
        "eps": 29.80, "bvps": 134.00, "fcf_per_share": 26.50, "dps": 13.00, "dividend_yield_pct": 2.05,
        "pe_ratio": 21.3, "sector_pe": 24.0, "pb_ratio": 4.7, "ev_ebitda": 13.2, "peg_ratio": 1.6,
        "roe_pct": 24.5, "roic_pct": 19.0, "debt_to_equity": 0.42, "operating_margin_pct": 25.4,
        "revenue_cagr_5y_pct": 10.5, "eps_cagr_5y_pct": 12.8, "beta": 1.05, "volatility_pct": 24.5,
        "max_drawdown_pct": -32.0, "liquidity_tier": "alta", "themes": ["Consumo"], "index_membership": ["CAC 40", "Euro Stoxx 50"],
        "quality_score": 90.0, "momentum_score": 52.0, "dividend_years": 14, "payout_ratio_pct": 44.0,
    },
    {
        "ticker": "AZN.L", "isin": "GB0009895292", "name": "AstraZeneca PLC", "asset_type": "acciones",
        "country": "GB", "country_name": "Reino Unido", "region": "Europa", "economic_bloc": "UK",
        "exchange": "LSE", "sector_gics": "Salud", "subsector": "Farmacéutica", "industry": "Oncología y Biofarma",
        "market_cap_tier": "mega", "market_cap_usd_m": 215000, "style": "growth", "factor": "calidad",
        "currency": "GBP", "functional_currency": "USD", "price": 108.40, "avg_price_3y": 111.00,
        "eps": 5.45, "bvps": 24.80, "fcf_per_share": 4.90, "dps": 2.40, "dividend_yield_pct": 2.21,
        "pe_ratio": 19.9, "sector_pe": 21.0, "pb_ratio": 4.4, "ev_ebitda": 14.1, "peg_ratio": 1.4,
        "roe_pct": 21.0, "roic_pct": 15.6, "debt_to_equity": 0.65, "operating_margin_pct": 24.0,
        "revenue_cagr_5y_pct": 14.0, "eps_cagr_5y_pct": 13.8, "beta": 0.68, "volatility_pct": 18.5,
        "max_drawdown_pct": -19.0, "liquidity_tier": "alta", "themes": ["Salud"], "index_membership": ["FTSE 100"],
        "quality_score": 86.0, "momentum_score": 66.0, "dividend_years": 12, "payout_ratio_pct": 44.0,
    },
    {
        "ticker": "NESN.SW", "isin": "CH0038863350", "name": "Nestlé S.A.", "asset_type": "acciones",
        "country": "CH", "country_name": "Suiza", "region": "Europa", "economic_bloc": "EFTA",
        "exchange": "SIX", "sector_gics": "Consumo básico", "subsector": "Alimentación", "industry": "Alimentación global",
        "market_cap_tier": "mega", "market_cap_usd_m": 238000, "style": "dividend", "factor": "baja_volatilidad",
        "currency": "CHF", "functional_currency": "CHF", "price": 78.90, "avg_price_3y": 98.50,
        "eps": 4.65, "bvps": 14.20, "fcf_per_share": 4.30, "dps": 3.05, "dividend_yield_pct": 3.86,
        "pe_ratio": 17.0, "sector_pe": 20.0, "pb_ratio": 5.5, "ev_ebitda": 13.5, "peg_ratio": 2.2,
        "roe_pct": 29.0, "roic_pct": 14.5, "debt_to_equity": 1.45, "operating_margin_pct": 17.2,
        "revenue_cagr_5y_pct": 3.5, "eps_cagr_5y_pct": 5.8, "beta": 0.52, "volatility_pct": 14.2,
        "max_drawdown_pct": -29.0, "liquidity_tier": "alta", "themes": ["Consumo"], "index_membership": ["SMI"],
        "quality_score": 81.0, "momentum_score": 45.0, "dividend_years": 29, "payout_ratio_pct": 65.0,
    },
    {
        "ticker": "ASML.AS", "isin": "NL0010273215", "name": "ASML Holding N.V.", "asset_type": "acciones",
        "country": "NL", "country_name": "Países Bajos", "region": "Europa", "economic_bloc": "UE",
        "exchange": "EURONEXT", "sector_gics": "Tecnología", "subsector": "Semiconductores", "industry": "Litografía EUV",
        "market_cap_tier": "mega", "market_cap_usd_m": 285000, "style": "growth", "factor": "calidad",
        "currency": "EUR", "functional_currency": "EUR", "price": 692.00, "avg_price_3y": 710.00,
        "eps": 21.40, "bvps": 39.80, "fcf_per_share": 18.20, "dps": 6.40, "dividend_yield_pct": 0.92,
        "pe_ratio": 32.3, "sector_pe": 29.0, "pb_ratio": 17.4, "ev_ebitda": 25.2, "peg_ratio": 1.7,
        "roe_pct": 52.0, "roic_pct": 38.0, "debt_to_equity": 0.34, "operating_margin_pct": 31.8,
        "revenue_cagr_5y_pct": 18.5, "eps_cagr_5y_pct": 22.0, "beta": 1.24, "volatility_pct": 31.0,
        "max_drawdown_pct": -36.0, "liquidity_tier": "alta", "themes": ["IA", "Semiconductores"], "index_membership": ["AEX", "Euro Stoxx 50"],
        "quality_score": 95.0, "momentum_score": 68.0, "dividend_years": 10, "payout_ratio_pct": 30.0,
    },
    {
        "ticker": "RACE.MI", "isin": "NL0011585146", "name": "Ferrari N.V.", "asset_type": "acciones",
        "country": "IT", "country_name": "Italia", "region": "Europa", "economic_bloc": "UE",
        "exchange": "BIT", "sector_gics": "Consumo discrecional", "subsector": "Automoción lujo", "industry": "Automóviles de lujo",
        "market_cap_tier": "large", "market_cap_usd_m": 82000, "style": "quality", "factor": "calidad",
        "currency": "EUR", "functional_currency": "EUR", "price": 418.00, "avg_price_3y": 345.00,
        "eps": 8.40, "bvps": 18.20, "fcf_per_share": 7.10, "dps": 2.44, "dividend_yield_pct": 0.58,
        "pe_ratio": 49.7, "sector_pe": 22.0, "pb_ratio": 22.9, "ev_ebitda": 30.1, "peg_ratio": 2.6,
        "roe_pct": 44.0, "roic_pct": 27.0, "debt_to_equity": 0.80, "operating_margin_pct": 27.9,
        "revenue_cagr_5y_pct": 11.8, "eps_cagr_5y_pct": 17.0, "beta": 0.85, "volatility_pct": 22.5,
        "max_drawdown_pct": -22.0, "liquidity_tier": "alta", "themes": ["Consumo"], "index_membership": ["FTSE MIB"],
        "quality_score": 91.0, "momentum_score": 82.0, "dividend_years": 8, "payout_ratio_pct": 29.0,
    },
    {
        "ticker": "7203.T", "isin": "JP3633400001", "name": "Toyota Motor Corp", "asset_type": "acciones",
        "country": "JP", "country_name": "Japón", "region": "Asia-Pacífico", "economic_bloc": "CPTPP",
        "exchange": "TSE", "sector_gics": "Consumo discrecional", "subsector": "Automoción", "industry": "Automoción global",
        "market_cap_tier": "mega", "market_cap_usd_m": 265000, "style": "value", "factor": "valor",
        "currency": "JPY", "functional_currency": "JPY", "price": 2760.00, "avg_price_3y": 2520.00,
        "eps": 335.00, "bvps": 2480.00, "fcf_per_share": 240.00, "dps": 85.00, "dividend_yield_pct": 3.08,
        "pe_ratio": 8.2, "sector_pe": 12.0, "pb_ratio": 1.1, "ev_ebitda": 7.4, "peg_ratio": 0.9,
        "roe_pct": 14.5, "roic_pct": 10.2, "debt_to_equity": 0.98, "operating_margin_pct": 11.4,
        "revenue_cagr_5y_pct": 8.4, "eps_cagr_5y_pct": 11.2, "beta": 0.82, "volatility_pct": 23.0,
        "max_drawdown_pct": -26.0, "liquidity_tier": "alta", "themes": ["Movilidad"], "index_membership": ["Nikkei 225", "TOPIX"],
        "quality_score": 78.0, "momentum_score": 64.0, "dividend_years": 10, "payout_ratio_pct": 25.0,
    },
    {
        "ticker": "0700.HK", "isin": "KYG875721634", "name": "Tencent Holdings", "asset_type": "acciones",
        "country": "CN", "country_name": "China", "region": "Asia-Pacífico", "economic_bloc": "RCEP",
        "exchange": "HKEX", "sector_gics": "Comunicación", "subsector": "Internet", "industry": "Plataformas digitales",
        "market_cap_tier": "mega", "market_cap_usd_m": 490000, "style": "value", "factor": "valor",
        "currency": "HKD", "functional_currency": "CNY", "price": 418.00, "avg_price_3y": 356.00,
        "eps": 24.50, "bvps": 102.00, "fcf_per_share": 22.80, "dps": 3.40, "dividend_yield_pct": 0.81,
        "pe_ratio": 17.1, "sector_pe": 22.0, "pb_ratio": 4.1, "ev_ebitda": 13.0, "peg_ratio": 1.1,
        "roe_pct": 21.5, "roic_pct": 17.4, "debt_to_equity": 0.38, "operating_margin_pct": 31.0,
        "revenue_cagr_5y_pct": 11.2, "eps_cagr_5y_pct": 15.0, "beta": 1.15, "volatility_pct": 34.0,
        "max_drawdown_pct": -45.0, "liquidity_tier": "alta", "themes": ["IA", "Emergentes"], "index_membership": ["Hang Seng"],
        "quality_score": 83.0, "momentum_score": 74.0, "dividend_years": 8, "payout_ratio_pct": 14.0,
    },
    {
        "ticker": "2330.TW", "isin": "TW0002330008", "name": "TSMC", "asset_type": "acciones",
        "country": "TW", "country_name": "Taiwán", "region": "Asia-Pacífico", "economic_bloc": "APAC",
        "exchange": "TWSE", "sector_gics": "Tecnología", "subsector": "Semiconductores", "industry": "Foundry avanzada",
        "market_cap_tier": "mega", "market_cap_usd_m": 880000, "style": "growth", "factor": "calidad",
        "currency": "TWD", "functional_currency": "TWD", "price": 1065.00, "avg_price_3y": 740.00,
        "eps": 44.50, "bvps": 152.00, "fcf_per_share": 34.00, "dps": 16.00, "dividend_yield_pct": 1.50,
        "pe_ratio": 23.9, "sector_pe": 28.0, "pb_ratio": 7.0, "ev_ebitda": 13.8, "peg_ratio": 1.2,
        "roe_pct": 29.5, "roic_pct": 25.0, "debt_to_equity": 0.25, "operating_margin_pct": 44.0,
        "revenue_cagr_5y_pct": 19.0, "eps_cagr_5y_pct": 21.5, "beta": 1.18, "volatility_pct": 29.0,
        "max_drawdown_pct": -33.0, "liquidity_tier": "alta", "themes": ["IA", "Semiconductores", "Emergentes"], "index_membership": ["TAIEX"],
        "quality_score": 94.0, "momentum_score": 89.0, "dividend_years": 15, "payout_ratio_pct": 36.0,
    },
    {
        "ticker": "005930.KS", "isin": "KR7005930003", "name": "Samsung Electronics", "asset_type": "acciones",
        "country": "KR", "country_name": "Corea del Sur", "region": "Asia-Pacífico", "economic_bloc": "RCEP",
        "exchange": "KRX", "sector_gics": "Tecnología", "subsector": "Hardware", "industry": "Memorias y Semiconductores",
        "market_cap_tier": "mega", "market_cap_usd_m": 280000, "style": "value", "factor": "valor",
        "currency": "KRW", "functional_currency": "KRW", "price": 59500.0, "avg_price_3y": 68000.0,
        "eps": 5400.0, "bvps": 54000.0, "fcf_per_share": 4200.0, "dps": 1444.0, "dividend_yield_pct": 2.43,
        "pe_ratio": 11.0, "sector_pe": 22.0, "pb_ratio": 1.1, "ev_ebitda": 6.2, "peg_ratio": 0.95,
        "roe_pct": 11.2, "roic_pct": 9.8, "debt_to_equity": 0.08, "operating_margin_pct": 13.5,
        "revenue_cagr_5y_pct": 6.2, "eps_cagr_5y_pct": 8.0, "beta": 1.08, "volatility_pct": 27.0,
        "max_drawdown_pct": -38.0, "liquidity_tier": "alta", "themes": ["IA", "Emergentes"], "index_membership": ["KOSPI"],
        "quality_score": 76.0, "momentum_score": 48.0, "dividend_years": 10, "payout_ratio_pct": 27.0,
    },
    {
        "ticker": "INFY.NS", "isin": "INE009A01021", "name": "Infosys Ltd", "asset_type": "acciones",
        "country": "IN", "country_name": "India", "region": "Asia-Pacífico", "economic_bloc": "BRICS",
        "exchange": "NSE", "sector_gics": "Tecnología", "subsector": "Servicios TI", "industry": "Consultoría digital",
        "market_cap_tier": "large", "market_cap_usd_m": 92000, "style": "quality", "factor": "calidad",
        "currency": "INR", "functional_currency": "USD", "price": 1890.00, "avg_price_3y": 1580.00,
        "eps": 67.50, "bvps": 215.00, "fcf_per_share": 64.00, "dps": 41.00, "dividend_yield_pct": 2.17,
        "pe_ratio": 28.0, "sector_pe": 27.0, "pb_ratio": 8.8, "ev_ebitda": 18.5, "peg_ratio": 2.0,
        "roe_pct": 31.5, "roic_pct": 28.0, "debt_to_equity": 0.09, "operating_margin_pct": 21.0,
        "revenue_cagr_5y_pct": 12.0, "eps_cagr_5y_pct": 11.5, "beta": 0.84, "volatility_pct": 23.5,
        "max_drawdown_pct": -27.0, "liquidity_tier": "alta", "themes": ["IA", "Emergentes"], "index_membership": ["NIFTY 50"],
        "quality_score": 87.0, "momentum_score": 75.0, "dividend_years": 12, "payout_ratio_pct": 61.0,
    },
    {
        "ticker": "WEGE3.SA", "isin": "BRWEGEACNOR0", "name": "WEG S.A.", "asset_type": "acciones",
        "country": "BR", "country_name": "Brasil", "region": "Latinoamérica", "economic_bloc": "MERCOSUR",
        "exchange": "B3", "sector_gics": "Industria", "subsector": "Equipos eléctricos", "industry": "Motores y Energía",
        "market_cap_tier": "large", "market_cap_usd_m": 42000, "style": "growth", "factor": "calidad",
        "currency": "BRL", "functional_currency": "BRL", "price": 54.20, "avg_price_3y": 41.00,
        "eps": 1.52, "bvps": 4.45, "fcf_per_share": 1.28, "dps": 0.72, "dividend_yield_pct": 1.33,
        "pe_ratio": 35.6, "sector_pe": 22.0, "pb_ratio": 12.2, "ev_ebitda": 24.5, "peg_ratio": 1.9,
        "roe_pct": 34.0, "roic_pct": 31.0, "debt_to_equity": 0.16, "operating_margin_pct": 21.8,
        "revenue_cagr_5y_pct": 21.0, "eps_cagr_5y_pct": 24.0, "beta": 0.78, "volatility_pct": 26.0,
        "max_drawdown_pct": -28.0, "liquidity_tier": "alta", "themes": ["Renovables", "Infraestructura", "Emergentes"], "index_membership": ["Ibovespa"],
        "quality_score": 90.0, "momentum_score": 84.0, "dividend_years": 15, "payout_ratio_pct": 47.0,
    },
    {
        "ticker": "WALMEX.MX", "isin": "MX01WA000038", "name": "Walmart de México", "asset_type": "acciones",
        "country": "MX", "country_name": "México", "region": "Latinoamérica", "economic_bloc": "USMCA",
        "exchange": "BMV", "sector_gics": "Consumo básico", "subsector": "Distribución", "industry": "Supermercados",
        "market_cap_tier": "large", "market_cap_usd_m": 51000, "style": "quality", "factor": "baja_volatilidad",
        "currency": "MXN", "functional_currency": "MXN", "price": 58.40, "avg_price_3y": 65.00,
        "eps": 3.05, "bvps": 12.10, "fcf_per_share": 2.95, "dps": 2.15, "dividend_yield_pct": 3.68,
        "pe_ratio": 19.1, "sector_pe": 21.0, "pb_ratio": 4.8, "ev_ebitda": 10.8, "peg_ratio": 1.7,
        "roe_pct": 26.5, "roic_pct": 21.0, "debt_to_equity": 0.30, "operating_margin_pct": 8.6,
        "revenue_cagr_5y_pct": 8.5, "eps_cagr_5y_pct": 9.8, "beta": 0.65, "volatility_pct": 19.0,
        "max_drawdown_pct": -22.0, "liquidity_tier": "alta", "themes": ["Consumo", "Emergentes"], "index_membership": ["IPC México"],
        "quality_score": 84.0, "momentum_score": 55.0, "dividend_years": 11, "payout_ratio_pct": 70.0,
    },
    {
        "ticker": "CSU.TO", "isin": "CA21037X1345", "name": "Constellation Software", "asset_type": "acciones",
        "country": "CA", "country_name": "Canadá", "region": "Norteamérica", "economic_bloc": "USMCA",
        "exchange": "TSX", "sector_gics": "Tecnología", "subsector": "Software vertical", "industry": "Software VMS",
        "market_cap_tier": "large", "market_cap_usd_m": 68000, "style": "growth", "factor": "calidad",
        "currency": "CAD", "functional_currency": "USD", "price": 4420.00, "avg_price_3y": 3450.00,
        "eps": 108.00, "bvps": 165.00, "fcf_per_share": 142.00, "dps": 5.40, "dividend_yield_pct": 0.12,
        "pe_ratio": 40.9, "sector_pe": 30.0, "pb_ratio": 26.8, "ev_ebitda": 24.0, "peg_ratio": 1.8,
        "roe_pct": 38.0, "roic_pct": 26.5, "debt_to_equity": 1.10, "operating_margin_pct": 16.5,
        "revenue_cagr_5y_pct": 22.0, "eps_cagr_5y_pct": 21.0, "beta": 0.72, "volatility_pct": 19.8,
        "max_drawdown_pct": -18.5, "liquidity_tier": "media", "themes": ["Software"], "index_membership": ["S&P/TSX 60"],
        "quality_score": 93.0, "momentum_score": 88.0, "dividend_years": 12, "payout_ratio_pct": 5.0,
    },
    {
        "ticker": "CSL.AX", "isin": "AU000000CSL8", "name": "CSL Limited", "asset_type": "acciones",
        "country": "AU", "country_name": "Australia", "region": "Asia-Pacífico", "economic_bloc": "CPTPP",
        "exchange": "ASX", "sector_gics": "Salud", "subsector": "Biotecnología", "industry": "Plasma y Vacunas",
        "market_cap_tier": "large", "market_cap_usd_m": 94000, "style": "quality", "factor": "calidad",
        "currency": "AUD", "functional_currency": "USD", "price": 284.50, "avg_price_3y": 278.00,
        "eps": 9.80, "bvps": 56.00, "fcf_per_share": 8.40, "dps": 4.10, "dividend_yield_pct": 1.44,
        "pe_ratio": 29.0, "sector_pe": 25.0, "pb_ratio": 5.1, "ev_ebitda": 18.2, "peg_ratio": 1.9,
        "roe_pct": 17.5, "roic_pct": 14.2, "debt_to_equity": 0.62, "operating_margin_pct": 25.5,
        "revenue_cagr_5y_pct": 10.5, "eps_cagr_5y_pct": 11.0, "beta": 0.62, "volatility_pct": 19.0,
        "max_drawdown_pct": -24.0, "liquidity_tier": "alta", "themes": ["Salud"], "index_membership": ["ASX 200"],
        "quality_score": 85.0, "momentum_score": 63.0, "dividend_years": 14, "payout_ratio_pct": 42.0,
    },
    {
        "ticker": "ATCO-A.ST", "isin": "SE0017486889", "name": "Atlas Copco AB", "asset_type": "acciones",
        "country": "SE", "country_name": "Suecia", "region": "Europa", "economic_bloc": "UE",
        "exchange": "NASDAQ Stockholm", "sector_gics": "Industria", "subsector": "Maquinaria", "industry": "Compresores y Vacío",
        "market_cap_tier": "large", "market_cap_usd_m": 81000, "style": "quality", "factor": "calidad",
        "currency": "SEK", "functional_currency": "SEK", "price": 176.50, "avg_price_3y": 162.00,
        "eps": 6.10, "bvps": 21.50, "fcf_per_share": 5.80, "dps": 2.90, "dividend_yield_pct": 1.64,
        "pe_ratio": 28.9, "sector_pe": 21.0, "pb_ratio": 8.2, "ev_ebitda": 19.5, "peg_ratio": 2.1,
        "roe_pct": 29.0, "roic_pct": 24.5, "debt_to_equity": 0.30, "operating_margin_pct": 22.1,
        "revenue_cagr_5y_pct": 11.0, "eps_cagr_5y_pct": 12.5, "beta": 1.05, "volatility_pct": 24.0,
        "max_drawdown_pct": -27.0, "liquidity_tier": "alta", "themes": ["Infraestructura"], "index_membership": ["OMX Stockholm 30"],
        "quality_score": 91.0, "momentum_score": 71.0, "dividend_years": 18, "payout_ratio_pct": 47.0,
    },
    {
        "ticker": "NOVO-B.CO", "isin": "DK0062498333", "name": "Novo Nordisk A/S", "asset_type": "acciones",
        "country": "DK", "country_name": "Dinamarca", "region": "Europa", "economic_bloc": "UE",
        "exchange": "NASDAQ Copenhagen", "sector_gics": "Salud", "subsector": "Farmacéutica", "industry": "Diabetes y Obesidad",
        "market_cap_tier": "mega", "market_cap_usd_m": 395000, "style": "growth", "factor": "calidad",
        "currency": "DKK", "functional_currency": "DKK", "price": 625.00, "avg_price_3y": 690.00,
        "eps": 23.40, "bvps": 31.00, "fcf_per_share": 20.50, "dps": 11.40, "dividend_yield_pct": 1.82,
        "pe_ratio": 26.7, "sector_pe": 23.0, "pb_ratio": 20.1, "ev_ebitda": 20.4, "peg_ratio": 1.35,
        "roe_pct": 78.0, "roic_pct": 52.0, "debt_to_equity": 0.42, "operating_margin_pct": 44.5,
        "revenue_cagr_5y_pct": 19.5, "eps_cagr_5y_pct": 22.5, "beta": 0.58, "volatility_pct": 26.5,
        "max_drawdown_pct": -34.0, "liquidity_tier": "alta", "themes": ["Salud"], "index_membership": ["OMX Copenhagen 25"],
        "quality_score": 95.0, "momentum_score": 58.0, "dividend_years": 26, "payout_ratio_pct": 48.0,
    },
    {
        "ticker": "D05.SI", "isin": "SG1L01001701", "name": "DBS Group Holdings", "asset_type": "acciones",
        "country": "SG", "country_name": "Singapur", "region": "Asia-Pacífico", "economic_bloc": "ASEAN",
        "exchange": "SGX", "sector_gics": "Finanzas", "subsector": "Banca", "industry": "Banca comercial Asia",
        "market_cap_tier": "large", "market_cap_usd_m": 88000, "style": "dividend", "factor": "valor",
        "currency": "SGD", "functional_currency": "SGD", "price": 43.20, "avg_price_3y": 34.50,
        "eps": 3.85, "bvps": 23.20, "fcf_per_share": 3.50, "dps": 2.16, "dividend_yield_pct": 5.00,
        "pe_ratio": 11.2, "sector_pe": 11.5, "pb_ratio": 1.86, "ev_ebitda": 9.0, "peg_ratio": 1.1,
        "roe_pct": 17.8, "roic_pct": 15.0, "debt_to_equity": 0.72, "operating_margin_pct": 48.0,
        "revenue_cagr_5y_pct": 10.2, "eps_cagr_5y_pct": 13.0, "beta": 0.75, "volatility_pct": 17.5,
        "max_drawdown_pct": -19.0, "liquidity_tier": "alta", "themes": ["Dividendos", "Asia"], "index_membership": ["STI"],
        "quality_score": 84.0, "momentum_score": 83.0, "dividend_years": 10, "payout_ratio_pct": 56.0,
    },
    {
        "ticker": "NPN.JO", "isin": "ZAE000015889", "name": "Naspers Limited", "asset_type": "acciones",
        "country": "ZA", "country_name": "Sudáfrica", "region": "África", "economic_bloc": "BRICS",
        "exchange": "JSE", "sector_gics": "Comunicación", "subsector": "Holding Internet", "industry": "Inversión tecnológica",
        "market_cap_tier": "large", "market_cap_usd_m": 41000, "style": "value", "factor": "valor",
        "currency": "ZAR", "functional_currency": "USD", "price": 4120.00, "avg_price_3y": 3550.00,
        "eps": 285.00, "bvps": 3900.00, "fcf_per_share": 210.00, "dps": 18.00, "dividend_yield_pct": 0.44,
        "pe_ratio": 14.5, "sector_pe": 20.0, "pb_ratio": 1.05, "ev_ebitda": 11.5, "peg_ratio": 1.0,
        "roe_pct": 13.0, "roic_pct": 11.5, "debt_to_equity": 0.25, "operating_margin_pct": 18.0,
        "revenue_cagr_5y_pct": 14.0, "eps_cagr_5y_pct": 14.5, "beta": 1.20, "volatility_pct": 33.0,
        "max_drawdown_pct": -42.0, "liquidity_tier": "alta", "themes": ["Emergentes", "IA"], "index_membership": ["JSE Top 40"],
        "quality_score": 74.0, "momentum_score": 70.0, "dividend_years": 6, "payout_ratio_pct": 10.0,
    },
    {
        "ticker": "KNSL", "isin": "US49714P1084", "name": "Kinsale Capital Group", "asset_type": "acciones",
        "country": "US", "country_name": "Estados Unidos", "region": "Norteamérica", "economic_bloc": "USMCA",
        "exchange": "NYSE", "sector_gics": "Finanzas", "subsector": "Seguros E&S", "industry": "Seguros especializados",
        "market_cap_tier": "small", "market_cap_usd_m": 10200, "style": "growth", "factor": "calidad",
        "currency": "USD", "functional_currency": "USD", "price": 445.00, "avg_price_3y": 385.00,
        "eps": 16.40, "bvps": 61.50, "fcf_per_share": 18.20, "dps": 0.60, "dividend_yield_pct": 0.13,
        "pe_ratio": 27.1, "sector_pe": 16.0, "pb_ratio": 7.2, "ev_ebitda": 20.0, "peg_ratio": 1.15,
        "roe_pct": 29.5, "roic_pct": 25.0, "debt_to_equity": 0.14, "operating_margin_pct": 32.0,
        "revenue_cagr_5y_pct": 31.0, "eps_cagr_5y_pct": 34.0, "beta": 0.89, "volatility_pct": 28.0,
        "max_drawdown_pct": -29.0, "liquidity_tier": "media", "themes": ["Small-cap calidad"], "index_membership": ["S&P MidCap 400"],
        "quality_score": 91.0, "momentum_score": 77.0, "dividend_years": 8, "payout_ratio_pct": 4.0,
    },
    # --- ETFs (con NAV, TER, AUM, réplica, distribución, domicilio, emisor) ---
    {
        "ticker": "VWCE.DE", "isin": "IE00BK5BQT80", "name": "Vanguard FTSE All-World UCITS ETF", "asset_type": "etfs",
        "country": "IE", "country_name": "Irlanda", "region": "Global", "economic_bloc": "UE",
        "exchange": "XETRA", "sector_gics": "Multi-sector", "subsector": "Renta Variable Global", "industry": "Indexado Global",
        "market_cap_tier": "mega", "market_cap_usd_m": 32000, "style": "blend", "factor": "mercado",
        "currency": "EUR", "functional_currency": "USD", "price": 132.40, "avg_price_3y": 112.00,
        "nav": 132.25, "aum_usd_m": 32000, "ter_pct": 0.22, "replication": "física", "distribution": "acumulación",
        "domicile": "IE", "issuer": "Vanguard", "strategy": "indexado", "benchmark_index": "FTSE All-World",
        "pe_ratio": 19.4, "sector_pe": 18.8, "dividend_yield_pct": 0.0, "beta": 1.00, "volatility_pct": 14.8,
        "max_drawdown_pct": -21.0, "liquidity_tier": "alta", "themes": ["Global Core"], "index_membership": ["FTSE All-World"],
        "quality_score": 92.0, "momentum_score": 79.0,
    },
    {
        "ticker": "SPY", "isin": "US78462F1030", "name": "SPDR S&P 500 ETF Trust", "asset_type": "etfs",
        "country": "US", "country_name": "Estados Unidos", "region": "Norteamérica", "economic_bloc": "USMCA",
        "exchange": "NYSE Arca", "sector_gics": "Multi-sector", "subsector": "Renta Variable EE.UU.", "industry": "Indexado S&P 500",
        "market_cap_tier": "mega", "market_cap_usd_m": 615000, "style": "blend", "factor": "mercado",
        "currency": "USD", "functional_currency": "USD", "price": 598.40, "avg_price_3y": 492.00,
        "nav": 598.10, "aum_usd_m": 615000, "ter_pct": 0.09, "replication": "física", "distribution": "distribución",
        "domicile": "US", "issuer": "State Street", "strategy": "indexado", "benchmark_index": "S&P 500",
        "pe_ratio": 22.8, "sector_pe": 19.5, "dividend_yield_pct": 1.24, "beta": 1.00, "volatility_pct": 15.2,
        "max_drawdown_pct": -24.5, "liquidity_tier": "alta", "themes": ["EE.UU. Core"], "index_membership": ["S&P 500"],
        "quality_score": 93.0, "momentum_score": 82.0,
    },
    {
        "ticker": "EEM", "isin": "US4642872349", "name": "iShares MSCI Emerging Markets ETF", "asset_type": "etfs",
        "country": "US", "country_name": "Estados Unidos", "region": "Emergentes", "economic_bloc": "Global",
        "exchange": "NYSE Arca", "sector_gics": "Multi-sector", "subsector": "Emergentes", "industry": "Indexado Emergentes",
        "market_cap_tier": "large", "market_cap_usd_m": 18500, "style": "value", "factor": "valor",
        "currency": "USD", "functional_currency": "USD", "price": 43.60, "avg_price_3y": 41.80,
        "nav": 43.80, "aum_usd_m": 18500, "ter_pct": 0.70, "replication": "física", "distribution": "distribución",
        "domicile": "US", "issuer": "BlackRock iShares", "strategy": "indexado", "benchmark_index": "MSCI Emerging Markets",
        "pe_ratio": 13.2, "sector_pe": 14.5, "dividend_yield_pct": 2.45, "beta": 1.05, "volatility_pct": 18.4,
        "max_drawdown_pct": -32.0, "liquidity_tier": "alta", "themes": ["Emergentes"], "index_membership": ["MSCI EM"],
        "quality_score": 78.0, "momentum_score": 65.0,
    },
    # --- OTROS 9 TIPOS DE ACTIVO ---
    {
        "ticker": "IE00B03HD191", "isin": "IE00B03HD191", "name": "Vanguard Global Stock Index Fund EUR", "asset_type": "fondos_indexados",
        "country": "IE", "country_name": "Irlanda", "region": "Global", "economic_bloc": "UE",
        "exchange": "OTC/Fund", "sector_gics": "Multi-sector", "subsector": "Indexado MSCI World", "industry": "Fondo indexado",
        "market_cap_tier": "mega", "market_cap_usd_m": 45000, "style": "blend", "factor": "mercado",
        "currency": "EUR", "functional_currency": "USD", "price": 48.20, "avg_price_3y": 40.50,
        "nav": 48.20, "ter_pct": 0.18, "beta": 1.00, "volatility_pct": 14.5, "liquidity_tier": "alta",
        "themes": ["Global Core"], "index_membership": ["MSCI World"], "quality_score": 91.0, "momentum_score": 77.0,
    },
    {
        "ticker": "US10Y", "isin": "US912828YV68", "name": "US Treasury 10-Year Note", "asset_type": "bonos",
        "country": "US", "country_name": "Estados Unidos", "region": "Norteamérica", "economic_bloc": "USMCA",
        "exchange": "TREASURY", "sector_gics": "Renta Fija", "subsector": "Deuda Soberana", "industry": "Bonos Gobierno",
        "market_cap_tier": "mega", "market_cap_usd_m": 999999, "style": "dividend", "factor": "baja_volatilidad",
        "currency": "USD", "functional_currency": "USD", "price": 97.80, "avg_price_3y": 98.20,
        "dividend_yield_pct": 4.25, "beta": 0.05, "volatility_pct": 6.8, "liquidity_tier": "alta",
        "themes": ["Preservación"], "index_membership": ["Bloomberg US Treasury"], "quality_score": 95.0, "momentum_score": 52.0,
    },
    {
        "ticker": "XAUUSD", "isin": "XC0009655157", "name": "Oro Spot (XAU/USD)", "asset_type": "materias_primas",
        "country": "CH", "country_name": "Suiza", "region": "Global", "economic_bloc": "Global",
        "exchange": "LBMA/COMEX", "sector_gics": "Materiales", "subsector": "Metales preciosos", "industry": "Oro físico",
        "market_cap_tier": "mega", "market_cap_usd_m": 999999, "style": "blend", "factor": "baja_volatilidad",
        "currency": "USD", "functional_currency": "USD", "price": 2655.00, "avg_price_3y": 2180.00,
        "beta": 0.08, "volatility_pct": 13.5, "liquidity_tier": "alta",
        "themes": ["Cobertura inflación"], "index_membership": ["LBMA Gold"], "quality_score": 85.0, "momentum_score": 86.0,
    },
    {
        "ticker": "EURUSD=X", "isin": "EU0009652759", "name": "Euro / Dólar estadounidense", "asset_type": "divisas",
        "country": "DE", "country_name": "Alemania", "region": "Europa", "economic_bloc": "UE",
        "exchange": "FX", "sector_gics": "Divisas", "subsector": "G10 FX", "industry": "Mercado Forex",
        "market_cap_tier": "mega", "market_cap_usd_m": 999999, "style": "blend", "factor": "baja_volatilidad",
        "currency": "USD", "functional_currency": "EUR", "price": 1.0520, "avg_price_3y": 1.0780,
        "beta": 0.10, "volatility_pct": 7.2, "liquidity_tier": "alta",
        "themes": ["Divisas"], "index_membership": ["G10 FX"], "quality_score": 80.0, "momentum_score": 48.0,
    },
    {
        "ticker": "BTC-USD", "isin": "XBT000000001", "name": "Bitcoin (BTC/USD)", "asset_type": "criptoactivos",
        "country": "US", "country_name": "Estados Unidos", "region": "Global", "economic_bloc": "Global",
        "exchange": "CRYPTO", "sector_gics": "Activos digitales", "subsector": "Capa 1", "industry": "Criptoactivo",
        "market_cap_tier": "mega", "market_cap_usd_m": 1950000, "style": "momentum", "factor": "momento",
        "currency": "USD", "functional_currency": "USD", "price": 97400.00, "avg_price_3y": 54000.00,
        "beta": 1.85, "volatility_pct": 58.0, "max_drawdown_pct": -76.0, "liquidity_tier": "alta",
        "themes": ["Activos digitales"], "index_membership": ["Crypto Top 10"], "quality_score": 72.0, "momentum_score": 92.0,
    },
    {
        "ticker": "O", "isin": "US7561091049", "name": "Realty Income Corp (REIT)", "asset_type": "reits",
        "country": "US", "country_name": "Estados Unidos", "region": "Norteamérica", "economic_bloc": "USMCA",
        "exchange": "NYSE", "sector_gics": "Inmobiliario", "subsector": "REIT Comercial", "industry": "Triple-Net Lease",
        "market_cap_tier": "large", "market_cap_usd_m": 49000, "style": "dividend", "factor": "baja_volatilidad",
        "currency": "USD", "functional_currency": "USD", "price": 56.80, "avg_price_3y": 60.20,
        "eps": 4.18, "bvps": 44.50, "fcf_per_share": 4.10, "dps": 3.16, "dividend_yield_pct": 5.56,
        "pe_ratio": 13.6, "sector_pe": 15.0, "beta": 0.78, "volatility_pct": 18.0, "liquidity_tier": "alta",
        "themes": ["Dividendos", "Infraestructura"], "index_membership": ["S&P 500"], "quality_score": 84.0, "momentum_score": 56.0,
        "dividend_years": 30, "payout_ratio_pct": 75.0,
    },
    {
        "ticker": "LU0106259558", "isin": "LU0106259558", "name": "Fundsmith Equity Fund T EUR", "asset_type": "fondos_inversion",
        "country": "GB", "country_name": "Reino Unido", "region": "Europa", "economic_bloc": "UK",
        "exchange": "Fund", "sector_gics": "Multi-sector", "subsector": "Gestión Activa Quality", "industry": "Fondo de inversión",
        "market_cap_tier": "large", "market_cap_usd_m": 28000, "style": "quality", "factor": "calidad",
        "currency": "EUR", "functional_currency": "GBP", "price": 67.40, "avg_price_3y": 59.80,
        "nav": 67.40, "ter_pct": 1.04, "beta": 0.86, "volatility_pct": 14.0, "liquidity_tier": "alta",
        "themes": ["Calidad global"], "index_membership": ["MSCI World Active"], "quality_score": 88.0, "momentum_score": 70.0,
    },
    {
        "ticker": "ES-PP-GLOBAL", "isin": "ES0149876543", "name": "Plan de Pensiones Indexado Global", "asset_type": "planes_pensiones",
        "country": "ES", "country_name": "España", "region": "Europa", "economic_bloc": "UE",
        "exchange": "DGSFP", "sector_gics": "Multi-sector", "subsector": "Jubilación", "industry": "Plan de pensiones",
        "market_cap_tier": "mid", "market_cap_usd_m": 850, "style": "blend", "factor": "mercado",
        "currency": "EUR", "functional_currency": "EUR", "price": 18.65, "avg_price_3y": 15.80,
        "nav": 18.65, "ter_pct": 0.45, "beta": 0.92, "volatility_pct": 13.8, "liquidity_tier": "media",
        "themes": ["Jubilación"], "index_membership": ["MSCI World"], "quality_score": 85.0, "momentum_score": 74.0,
    },
    {
        "ticker": "ES=F", "isin": "XC0009690048", "name": "E-mini S&P 500 Futures", "asset_type": "derivados",
        "country": "US", "country_name": "Estados Unidos", "region": "Norteamérica", "economic_bloc": "USMCA",
        "exchange": "CME", "sector_gics": "Derivados", "subsector": "Futuros sobre índice", "industry": "Futuros",
        "market_cap_tier": "mega", "market_cap_usd_m": 999999, "style": "momentum", "factor": "mercado",
        "currency": "USD", "functional_currency": "USD", "price": 6012.50, "avg_price_3y": 5020.00,
        "beta": 1.00, "volatility_pct": 16.0, "liquidity_tier": "alta",
        "themes": ["Cobertura"], "index_membership": ["S&P 500"], "quality_score": 80.0, "momentum_score": 82.0,
    },
]


def query_catalog(
    *,
    asset_type: Optional[str] = None,
    country: Optional[str] = None,
    region: Optional[str] = None,
    sector: Optional[str] = None,
    style: Optional[str] = None,
    factor: Optional[str] = None,
    currency: Optional[str] = None,
    market_cap_tier: Optional[str] = None,
    theme: Optional[str] = None,
    query: Optional[str] = None,
    sort_by: str = "quality_score",
) -> list[dict[str, Any]]:
    items = list(GLOBAL_ASSET_CATALOG)
    if asset_type and asset_type != "all":
        items = [a for a in items if a["asset_type"] == asset_type]
    if country and country != "all":
        items = [a for a in items if a["country"].upper() == country.upper()]
    if region and region != "all":
        items = [a for a in items if a["region"].lower() == region.lower()]
    if sector and sector != "all":
        items = [a for a in items if sector.lower() in a["sector_gics"].lower()]
    if style and style != "all":
        items = [a for a in items if a["style"].lower() == style.lower()]
    if factor and factor != "all":
        items = [a for a in items if a["factor"].lower() == factor.lower()]
    if currency and currency != "all":
        items = [a for a in items if a["currency"].upper() == currency.upper()]
    if market_cap_tier and market_cap_tier != "all":
        items = [a for a in items if a["market_cap_tier"].lower() == market_cap_tier.lower()]
    if theme and theme != "all":
        t = theme.lower()
        items = [a for a in items if any(t in th.lower() for th in a.get("themes", []))]
    if query and query.strip():
        q = query.strip().lower()
        items = [
            a for a in items
            if q in a["ticker"].lower()
            or q in a["name"].lower()
            or q in a.get("isin", "").lower()
            or q in a["country_name"].lower()
            or q in a["sector_gics"].lower()
            or q in a["asset_type"].lower()
        ]

    reverse = sort_by in ("quality_score", "momentum_score", "market_cap_usd_m", "dividend_yield_pct")
    items.sort(key=lambda x: float(x.get(sort_by) or 0.0), reverse=reverse)
    return items


def find_catalog_asset(symbol: str) -> Optional[dict[str, Any]]:
    sym = symbol.upper().strip()
    for a in GLOBAL_ASSET_CATALOG:
        if a["ticker"].upper() == sym or a.get("isin", "").upper() == sym:
            return dict(a)
    return None


def catalog_coverage_summary() -> dict[str, Any]:
    countries = sorted({(a["country"], a["country_name"], a["region"]) for a in GLOBAL_ASSET_CATALOG})
    by_type = {t["id"]: sum(1 for a in GLOBAL_ASSET_CATALOG if a["asset_type"] == t["id"]) for t in ASSET_TYPES}
    return {
        "total_assets": len(GLOBAL_ASSET_CATALOG),
        "countries_count": len(countries),
        "countries": [{"code": c[0], "name": c[1], "region": c[2]} for c in countries],
        "asset_types": ASSET_TYPES,
        "count_by_type": by_type,
    }
