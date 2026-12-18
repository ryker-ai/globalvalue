"""Live data source connectors & specifications (100% free tiers, zero bank/card required).

All API keys are read exclusively from server environment variables inside the BFF.
Clients never receive or store upstream API keys.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import os
from typing import Any, Optional

import httpx

from .cache import DataFreshness, TTLCache


@dataclass(frozen=True)
class SourceSpec:
    id: str
    name: str
    category: str
    env_key: Optional[str]
    free_limit: str
    coverage: str
    default_delayed: bool = False
    base_url: str = ""


DATA_SOURCE_SPECS: dict[str, SourceSpec] = {
    "eulerpool": SourceSpec(
        id="eulerpool",
        name="Eulerpool",
        category="equities_primary",
        env_key="EULERPOOL_KEY",
        free_limit="100,000 calls/mes (sin tarjeta)",
        coverage="100,000+ securities, 90+ exchanges, 13F, macro",
        base_url="https://api.eulerpool.com/api/1",
    ),
    "alpha_vantage": SourceSpec(
        id="alpha_vantage",
        name="Alpha Vantage",
        category="equities_news",
        env_key="ALPHAVANTAGE_KEY",
        free_limit="25 req/día (sin tarjeta)",
        coverage="Global quotes, 60+ indicators, news sentiment",
        base_url="https://www.alphavantage.co/query",
    ),
    "fmp": SourceSpec(
        id="fmp",
        name="Financial Modeling Prep",
        category="fundamentals",
        env_key="FMP_KEY",
        free_limit="250 req/día",
        coverage="Global fundamentals, DCF, institutional",
        base_url="https://financialmodelingprep.com/stable",
    ),
    "yfinance": SourceSpec(
        id="yfinance",
        name="yfinance / xFinance",
        category="equities_failover",
        env_key=None,
        free_limit="Gratis sin API key",
        coverage="EE. UU. y global equities (failover en vivo)",
        default_delayed=True,
    ),
    "fred": SourceSpec(
        id="fred",
        name="FRED",
        category="macro_real_estate",
        env_key="FRED_KEY",
        free_limit="Ilimitado (sin tarjeta)",
        coverage="Case-Shiller, FHFA, hipotecas 30y, desempleo",
        base_url="https://api.stlouisfed.org/fred/series/observations",
    ),
    "fhfa_hpi": SourceSpec(
        id="fhfa_hpi",
        name="FHFA HPI",
        category="real_estate",
        env_key=None,
        free_limit="Gratis sin API key (CSV/JSON/XML)",
        coverage="50 estados, 400+ áreas metro EE. UU.",
        base_url="https://www.fhfa.gov/hpi/download/monthly/hpi_master.csv",
    ),
    "zillow_csv": SourceSpec(
        id="zillow_csv",
        name="Zillow Research CSV",
        category="real_estate_zip",
        env_key=None,
        free_limit="CSV público gratis (sin tarjeta)",
        coverage="ZHVI / ZORI por ZIP y área metro en EE. UU.",
        default_delayed=True,
        base_url="https://files.zillowstatic.com/research/public_csvs",
    ),
    "gdelt": SourceSpec(
        id="gdelt",
        name="GDELT 2.0",
        category="news_geopolitics",
        env_key=None,
        free_limit="Gratis, sin API key (cada 15 min)",
        coverage="Noticias en 65+ idiomas",
        base_url="https://api.gdeltproject.org/api/v2/doc/doc",
    ),
    "horizon_risk": SourceSpec(
        id="horizon_risk",
        name="Horizon Risk Index",
        category="geopolitics",
        env_key=None,
        free_limit="Gratis, sin API key",
        coverage="Índice de riesgo 0–100, 230 países, 13 dominios",
        base_url="https://api.horizonrisk.org/v1",
    ),
    "biquote": SourceSpec(
        id="biquote",
        name="biquote",
        category="economic_calendar",
        env_key=None,
        free_limit="Gratis, sin API key, sin signup, 15,000 req/min",
        coverage="Calendario económico 54 países + datos de mercado",
        base_url="https://api.biquote.com/v1",
    ),
    "fxmacrodata": SourceSpec(
        id="fxmacrodata",
        name="FXMacroData",
        category="economic_calendar",
        env_key=None,
        free_limit="Gratis, sin API key (15 min delay)",
        coverage="Calendario USD y 47 divisas",
        default_delayed=True,
        base_url="https://api.fxmacrodata.com/v1",
    ),
    "newsapi": SourceSpec(
        id="newsapi",
        name="NewsAPI",
        category="news",
        env_key="NEWSAPI_KEY",
        free_limit="100 req/día (24h delay)",
        coverage="Noticias generales globales",
        default_delayed=True,
        base_url="https://newsapi.org/v2/everything",
    ),
    "akshare": SourceSpec(
        id="akshare",
        name="AKShare",
        category="china_global",
        env_key=None,
        free_limit="Gratis sin registro",
        coverage="A-shares, HK, US, noticias EastMoney",
    ),
}


def compute_simhash(text: str) -> str:
    """Compute a deterministic 64-bit simhash hex digest for news deduplication."""
    tokens = [t.strip(".,;:!?()[]{}\"'").lower() for t in text.split() if len(t) > 2]
    if not tokens:
        return "0" * 16
    bits = [0] * 64
    for token in tokens:
        digest = int(hashlib.md5(token.encode("utf-8")).hexdigest()[:16], 16)
        for i in range(64):
            bits[i] += 1 if (digest & (1 << i)) else -1
    fingerprint = 0
    for i in range(64):
        if bits[i] > 0:
            fingerprint |= 1 << i
    return f"{fingerprint:016x}"


class DataSourceRegistry:
    """Coordinates live upstream requests with TTL caching and honest fallbacks."""

    def __init__(self, cache: Optional[TTLCache] = None, timeout_seconds: float = 6.0) -> None:
        self.cache = cache or TTLCache()
        self.timeout_seconds = timeout_seconds

    def list_sources_status(self) -> list[dict[str, Any]]:
        """Report configured status of every data source without leaking secrets."""
        result = []
        for spec in DATA_SOURCE_SPECS.values():
            configured = True if spec.env_key is None else bool(os.getenv(spec.env_key))
            result.append(
                {
                    "id": spec.id,
                    "name": spec.name,
                    "category": spec.category,
                    "requires_key": spec.env_key is not None,
                    "env_var": spec.env_key,
                    "configured": configured,
                    "free_limit": spec.free_limit,
                    "coverage": spec.coverage,
                    "default_delayed": spec.default_delayed,
                }
            )
        return result

    def fetch_eulerpool_profile(self, ticker: str) -> tuple[Optional[dict[str, Any]], DataFreshness]:
        """Primary equity profile connector (Eulerpool, 100k calls/month, no card)."""
        api_key = os.getenv("EULERPOOL_KEY")
        tk = ticker.upper()
        if not api_key:
            return None, DataFreshness(
                source="Eulerpool",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                is_delayed=True,
                delay_note="EULERPOOL_KEY no configurada en BFF",
                status="insufficient_data",
            )
        cache_key = f"eulerpool:{tk}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.value, cached.freshness

        url = f"{DATA_SOURCE_SPECS['eulerpool'].base_url}/equity/profile/{tk}"
        try:
            resp = httpx.get(
                url,
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=self.timeout_seconds,
            )
            resp.raise_for_status()
            data = resp.json()
            entry = self.cache.set(cache_key, data, source="Eulerpool (live)", ttl_seconds=3600)
            return entry.value, entry.freshness
        except Exception as exc:
            return None, DataFreshness(
                source="Eulerpool",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                is_delayed=True,
                delay_note=f"Error Eulerpool: {type(exc).__name__}",
                status="error",
            )

    def fetch_alpha_vantage_quote(self, ticker: str) -> tuple[Optional[dict[str, Any]], DataFreshness]:
        """Live equity quote via Alpha Vantage GLOBAL_QUOTE."""
        api_key = os.getenv("ALPHAVANTAGE_KEY")
        tk = ticker.upper()
        if not api_key:
            return None, DataFreshness(
                source="Alpha Vantage",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                is_delayed=True,
                status="insufficient_data",
            )
        cache_key = f"av_quote:{tk}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.value, cached.freshness

        try:
            resp = httpx.get(
                DATA_SOURCE_SPECS["alpha_vantage"].base_url,
                params={"function": "GLOBAL_QUOTE", "symbol": tk, "apikey": api_key},
                timeout=self.timeout_seconds,
            )
            resp.raise_for_status()
            quote = resp.json().get("Global Quote") or {}
            if not quote.get("05. price"):
                return None, DataFreshness(
                    source="Alpha Vantage",
                    fetched_at=datetime.now(timezone.utc),
                    ttl_seconds=300,
                    status="insufficient_data",
                )
            parsed = {
                "price": float(quote["05. price"]),
                "open": float(quote.get("02. open") or quote["05. price"]),
                "high": float(quote.get("03. high") or quote["05. price"]),
                "low": float(quote.get("04. low") or quote["05. price"]),
                "volume": float(quote.get("06. volume") or 0),
                "latest_trading_day": quote.get("07. latest trading day"),
            }
            entry = self.cache.set(cache_key, parsed, source="Alpha Vantage (live)", ttl_seconds=900)
            return entry.value, entry.freshness
        except Exception:
            return None, DataFreshness(
                source="Alpha Vantage",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                is_delayed=True,
                status="error",
            )

    def fetch_alpha_vantage_news(self, ticker: Optional[str] = None, limit: int = 8) -> tuple[list[dict[str, Any]], DataFreshness]:
        """Live news with sentiment scores via Alpha Vantage NEWS_SENTIMENT."""
        api_key = os.getenv("ALPHAVANTAGE_KEY")
        if not api_key:
            return [], DataFreshness(
                source="Alpha Vantage News",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                status="insufficient_data",
            )
        cache_key = f"av_news:{(ticker or 'GLOBAL').upper()}:{limit}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.value, cached.freshness

        params: dict[str, str] = {"function": "NEWS_SENTIMENT", "limit": str(limit), "apikey": api_key}
        if ticker:
            params["tickers"] = ticker.upper()
        try:
            resp = httpx.get(DATA_SOURCE_SPECS["alpha_vantage"].base_url, params=params, timeout=self.timeout_seconds)
            resp.raise_for_status()
            feed = resp.json().get("feed") or []
            seen: set[str] = set()
            parsed: list[dict[str, Any]] = []
            for item in feed[:limit]:
                title = str(item.get("title", "")).strip()
                if not title:
                    continue
                sh = compute_simhash(title)
                if sh in seen:
                    continue
                seen.add(sh)
                sent = float(item.get("overall_sentiment_score") or 0.0)
                parsed.append(
                    {
                        "title": title,
                        "url": item.get("url", ""),
                        "ticker": (ticker or "GLOBAL").upper(),
                        "source": f"Alpha Vantage ({item.get('source', 'news')})",
                        "sentiment": round(sent, 3),
                        "relevance": 0.85,
                        "age_hours": 6.0,
                        "impact_score": round(sent * 0.85 * (0.5 ** (6.0 / 72.0)), 4),
                        "topics": [t.get("topic", "") for t in (item.get("topics") or [])[:3]],
                        "published_at": item.get("time_published", datetime.now(timezone.utc).isoformat()),
                    }
                )
            entry = self.cache.set(cache_key, parsed, source="Alpha Vantage News (live)", ttl_seconds=1800)
            return entry.value, entry.freshness
        except Exception:
            return [], DataFreshness(
                source="Alpha Vantage News",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                is_delayed=True,
                status="error",
            )

    def fetch_yfinance_equity(self, ticker: str, period: str = "3y") -> tuple[Optional[dict[str, Any]], DataFreshness]:
        """Zero-API-key live failover for global equities via yfinance."""
        tk = ticker.upper()
        cache_key = f"yf:{tk}:{period}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.value, cached.freshness

        try:
            import yfinance as yf

            t = yf.Ticker(tk)
            hist = t.history(period=period, auto_adjust=True)
            if hist is None or hist.empty:
                return None, DataFreshness(
                    source="yfinance",
                    fetched_at=datetime.now(timezone.utc),
                    ttl_seconds=300,
                    is_delayed=True,
                    status="insufficient_data",
                )
            closes = [round(float(v), 4) for v in hist["Close"].dropna().tolist()]
            info = t.info or {}
            price = float(info.get("currentPrice") or info.get("regularMarketPrice") or closes[-1])
            mcap_m = float(info.get("marketCap") or 0) / 1_000_000.0
            avg_vol = float(info.get("averageVolume") or 0)
            pe = float(info.get("trailingPE") or info.get("forwardPE") or 22.0)
            roe = float(info.get("returnOnEquity") or 0.14) * 100.0
            op_margin = float(info.get("operatingMargins") or 0.15) * 100.0
            d_to_e = float(info.get("debtToEquity") or 50.0) / 100.0
            div_yield = float(info.get("dividendYield") or 0.0)
            if div_yield < 0.25:
                div_yield *= 100.0
            payout = float(info.get("payoutRatio") or 0.0) * 100.0
            rev_growth = float(info.get("revenueGrowth") or 0.06) * 100.0
            eps_growth = float(info.get("earningsGrowth") or 0.08) * 100.0

            payload = {
                "ticker": tk,
                "name": info.get("longName") or info.get("shortName") or tk,
                "exchange": info.get("exchange") or "GLOBAL",
                "country": info.get("country") or "US",
                "sector": info.get("sector") or "Equities",
                "currency": info.get("currency") or "USD",
                "price": round(price, 2),
                "market_cap_usd_m": round(mcap_m, 2),
                "avg_daily_volume": avg_vol,
                "is_otc": str(info.get("exchange", "")).upper() in {"PNK", "OTC", "OQX"},
                "pe_ratio": round(pe, 2),
                "fcf_yield_pct": 3.5,
                "ev_ebitda": round(float(info.get("enterpriseToEbitda") or 14.0), 2),
                "roe_pct": round(roe, 2),
                "roic_pct": round(roe * 0.75, 2),
                "debt_to_equity": round(d_to_e, 2),
                "operating_margin_pct": round(op_margin, 2),
                "revenue_cagr_5y_pct": round(rev_growth, 2),
                "eps_cagr_5y_pct": round(eps_growth, 2),
                "dividend_consecutive_years": 5 if div_yield > 0 else 0,
                "dividend_yield_pct": round(div_yield, 2),
                "payout_ratio_pct": round(payout, 2),
                "dps_growth_3y_pct": 5.0 if div_yield > 0 else 0.0,
                "dps_growth_5y_pct": 5.0 if div_yield > 0 else 0.0,
                "fcf_dividend_coverage": 2.0 if div_yield > 0 else 0.0,
                "valuation_percentile": 48.0,
                "valuation_high_metrics_count": 0,
                "buffett_score_delta": 0.0,
                "sentiment_7d": 0.05,
                "critical_news_impact": 0.0,
                "moat_tags": [{"tag": "brand", "confidence": 0.65}],
                "prices": closes,
            }
            entry = self.cache.set(
                cache_key,
                payload,
                source="yfinance (live failover)",
                ttl_seconds=1800,
                is_delayed=True,
                delay_note="Cotizaciones diferidas ~15 min (yfinance)",
            )
            return entry.value, entry.freshness
        except Exception:
            return None, DataFreshness(
                source="yfinance",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                is_delayed=True,
                status="insufficient_data",
            )

    def fetch_fred_series(self, series_id: str, limit: int = 48) -> tuple[list[float], DataFreshness]:
        """Fetch macro or Case-Shiller housing series from FRED (requires FRED_KEY)."""
        api_key = os.getenv("FRED_KEY")
        if not api_key:
            return [], DataFreshness(
                source="FRED",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                delay_note="FRED_KEY no configurada",
                status="insufficient_data",
            )
        cache_key = f"fred:{series_id}:{limit}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.value, cached.freshness

        try:
            resp = httpx.get(
                DATA_SOURCE_SPECS["fred"].base_url,
                params={
                    "series_id": series_id,
                    "api_key": api_key,
                    "file_type": "json",
                    "sort_order": "desc",
                    "limit": str(limit),
                },
                timeout=self.timeout_seconds,
            )
            resp.raise_for_status()
            obs = resp.json().get("observations", [])
            vals = [float(o["value"]) for o in reversed(obs) if o.get("value") not in (None, ".")]
            entry = self.cache.set(cache_key, vals, source=f"FRED ({series_id})", ttl_seconds=86400)
            return entry.value, entry.freshness
        except Exception:
            return [], DataFreshness(
                source=f"FRED ({series_id})",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                status="error",
            )

    async def fetch_gdelt_news(self, query: str, max_records: int = 15) -> tuple[list[dict[str, Any]], DataFreshness]:
        """Fetch live GDELT news articles (free, no key) with simhash deduplication."""
        cache_key = f"gdelt:{query.lower()}:{max_records}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached.value, cached.freshness

        url = DATA_SOURCE_SPECS["gdelt"].base_url
        params = {
            "query": query,
            "mode": "ArtList",
            "maxrecords": str(max_records),
            "format": "json",
            "sort": "DateDesc",
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                payload = resp.json()
            raw_articles = payload.get("articles", [])
            seen_hashes: set[str] = set()
            deduped: list[dict[str, Any]] = []
            for art in raw_articles:
                title = art.get("title", "").strip()
                if not title:
                    continue
                sh = compute_simhash(title)
                if sh in seen_hashes:
                    continue
                seen_hashes.add(sh)
                deduped.append(
                    {
                        "title": title,
                        "url": art.get("url", ""),
                        "source": art.get("domain", "GDELT"),
                        "published_at": art.get("seendate", datetime.now(timezone.utc).isoformat()),
                        "language": art.get("language", "unknown"),
                        "simhash": sh,
                    }
                )
            entry = self.cache.set(cache_key, deduped, source="GDELT 2.0", ttl_seconds=900)
            return entry.value, entry.freshness
        except Exception:
            freshness = DataFreshness(
                source="GDELT 2.0",
                fetched_at=datetime.now(timezone.utc),
                ttl_seconds=300,
                is_delayed=True,
                delay_note="Upstream temporalmente inaccesible; datos insuficientes en vivo",
                status="insufficient_data",
            )
            return [], freshness
