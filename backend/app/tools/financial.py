import asyncio
import logging
import re
from datetime import date, timedelta
from typing import Any

import httpx

from app.tools.normalizer import Citation, ContextPayload

logger = logging.getLogger(__name__)

_POLYGON_SNAPSHOT_URL = (
    "https://api.polygon.io/v2/snapshot/locale/us/markets/stocks/tickers/{ticker}"
)
_POLYGON_DETAILS_URL = (
    "https://api.polygon.io/v3/reference/tickers/{ticker}"
)
_POLYGON_AGGS_URL = (
    "https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/day/{from_date}/{to_date}"
)
_POLYGON_FINANCIALS_URL = (
    "https://api.polygon.io/vX/reference/financials"
)
_FRED_GDP_URL = (
    "https://fred.stlouisfed.org/graph/fredgraph.json?id=GDP"
)

# Regex for valid stock ticker: 1-5 uppercase letters, optionally a class suffix like .A
_TICKER_RE = re.compile(r"^[A-Z]{1,5}(\.[A-Z])?$")


def _looks_like_ticker(entity: str) -> bool:
    """Return True if entity looks like a US equity ticker symbol."""
    return bool(_TICKER_RE.match(entity.strip().upper()))


async def _fetch_polygon_snapshot(ticker: str, api_key: str) -> dict[str, Any] | None:
    """Fetch a stock snapshot from Polygon.io. Returns parsed dict or None."""
    url = _POLYGON_SNAPSHOT_URL.format(ticker=ticker.upper())
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params={"apiKey": api_key})
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                logger.info("financial: ticker %s not found on Polygon", ticker)
            else:
                logger.warning(
                    "financial: Polygon returned %s for %s", response.status_code, ticker
                )
    except Exception as exc:
        logger.warning("financial: Polygon fetch error for %s — %s", ticker, exc)
    return None


async def _fetch_ticker_details(ticker: str, api_key: str) -> dict[str, Any] | None:
    """Fetch ticker reference details (fundamentals) from Polygon /v3/reference/tickers.

    Returns parsed dict or None on any error or non-200 response.
    """
    url = _POLYGON_DETAILS_URL.format(ticker=ticker.upper())
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params={"apiKey": api_key})
            if response.status_code == 200:
                return response.json()
            elif response.status_code in (403, 404):
                logger.info(
                    "financial: ticker details unavailable for %s (HTTP %s)",
                    ticker, response.status_code,
                )
            else:
                logger.warning(
                    "financial: Polygon details returned %s for %s",
                    response.status_code, ticker,
                )
    except Exception as exc:
        logger.warning("financial: Polygon details fetch error for %s — %s", ticker, exc)
    return None


async def _fetch_price_history(ticker: str, api_key: str) -> dict[str, Any] | None:
    """Fetch daily OHLCV aggregates for the last 365 days from Polygon.

    Used to compute 52-week high/low and 5-day change.
    Returns parsed dict or None on any error or non-200 response.
    """
    to_date = date.today()
    from_date = to_date - timedelta(days=365)
    url = _POLYGON_AGGS_URL.format(
        ticker=ticker.upper(),
        from_date=from_date.isoformat(),
        to_date=to_date.isoformat(),
    )
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                url,
                params={"adjusted": "true", "sort": "asc", "limit": 365, "apiKey": api_key},
            )
            if response.status_code == 200:
                return response.json()
            elif response.status_code in (403, 404):
                logger.info(
                    "financial: price history unavailable for %s (HTTP %s)",
                    ticker, response.status_code,
                )
            else:
                logger.warning(
                    "financial: Polygon aggs returned %s for %s",
                    response.status_code, ticker,
                )
    except Exception as exc:
        logger.warning("financial: Polygon aggs fetch error for %s — %s", ticker, exc)
    return None


async def _fetch_earnings(ticker: str, api_key: str) -> dict[str, Any] | None:
    """Fetch the most recent quarterly financials from Polygon /vX/reference/financials.

    Returns parsed dict or None on any error or non-200 response.
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                _POLYGON_FINANCIALS_URL,
                params={
                    "ticker": ticker.upper(),
                    "timeframe": "quarterly",
                    "limit": 1,
                    "sort": "period_of_report_date",
                    "order": "desc",
                    "apiKey": api_key,
                },
            )
            if response.status_code == 200:
                return response.json()
            elif response.status_code in (403, 404):
                logger.info(
                    "financial: earnings unavailable for %s (HTTP %s)",
                    ticker, response.status_code,
                )
            else:
                logger.warning(
                    "financial: Polygon financials returned %s for %s",
                    response.status_code, ticker,
                )
    except Exception as exc:
        logger.warning("financial: Polygon financials fetch error for %s — %s", ticker, exc)
    return None


def _parse_polygon_snapshot(data: dict[str, Any], ticker: str) -> str | None:
    """Extract a human-readable price summary from a Polygon snapshot response."""
    try:
        ticker_data = data.get("ticker", {})
        day = ticker_data.get("day", {})
        prev_day = ticker_data.get("prevDay", {})

        current_price = ticker_data.get("lastTrade", {}).get("p") or day.get("c")
        if current_price is None:
            return None

        open_price = day.get("o")
        prev_close = prev_day.get("c")

        if prev_close and prev_close != 0:
            change = current_price - prev_close
            change_pct = (change / prev_close) * 100
            direction = "up" if change >= 0 else "down"
            return (
                f"{ticker.upper()} is trading at ${current_price:,.2f}, "
                f"{direction} {abs(change_pct):.2f}% (${abs(change):,.2f}) today."
            )
        else:
            return f"{ticker.upper()} is trading at ${current_price:,.2f}."
    except Exception as exc:
        logger.warning("financial: parse error for %s — %s", ticker, exc)
        return None


def _parse_ticker_details(data: dict[str, Any]) -> dict[str, Any]:
    """Extract market cap and description from a Polygon /v3/reference/tickers response.

    Returns a dict with keys 'market_cap' (float | None) and 'description' (str | None).
    """
    out: dict[str, Any] = {"market_cap": None, "description": None}
    try:
        results = data.get("results", {})
        if not isinstance(results, dict):
            return out

        market_cap = results.get("market_cap")
        if market_cap:
            out["market_cap"] = float(market_cap)

        desc = results.get("description") or ""
        if desc:
            # Trim to the first sentence for voice brevity
            first_sentence = desc.split(".")[0].strip()
            if first_sentence:
                out["description"] = first_sentence + "."
    except Exception as exc:
        logger.warning("financial: details parse error — %s", exc)
    return out


def _format_large_number(value: float) -> str:
    """Format a large number as a compact string (e.g. 3.2T, 124.3B, 45.6M)."""
    if value >= 1e12:
        return f"${value / 1e12:.1f}T"
    if value >= 1e9:
        return f"${value / 1e9:.1f}B"
    if value >= 1e6:
        return f"${value / 1e6:.1f}M"
    return f"${value:,.0f}"


def _parse_price_history(data: dict[str, Any]) -> dict[str, Any]:
    """Compute 52-week high/low and 5-day change from Polygon aggregates response.

    Returns a dict with keys:
      'week52_high' (float | None), 'week52_low' (float | None),
      'five_day_change_pct' (float | None).
    """
    out: dict[str, Any] = {
        "week52_high": None,
        "week52_low": None,
        "five_day_change_pct": None,
    }
    try:
        results = data.get("results")
        if not results or not isinstance(results, list) or len(results) == 0:
            return out

        highs = [bar["h"] for bar in results if "h" in bar]
        lows = [bar["l"] for bar in results if "l" in bar]
        if highs:
            out["week52_high"] = max(highs)
        if lows:
            out["week52_low"] = min(lows)

        # 5-day change: compare close of last bar vs close 5 bars back
        closes = [bar["c"] for bar in results if "c" in bar]
        if len(closes) >= 6:
            recent_close = closes[-1]
            five_days_ago_close = closes[-6]
            if five_days_ago_close and five_days_ago_close != 0:
                out["five_day_change_pct"] = (
                    (recent_close - five_days_ago_close) / five_days_ago_close
                ) * 100
    except Exception as exc:
        logger.warning("financial: price history parse error — %s", exc)
    return out


def _parse_earnings(data: dict[str, Any]) -> dict[str, Any]:
    """Extract the most recent quarter's revenue, net income, and EPS from Polygon financials.

    Returns a dict with keys:
      'period' (str | None), 'revenue' (float | None),
      'net_income' (float | None), 'eps_diluted' (float | None).
    """
    out: dict[str, Any] = {
        "period": None,
        "revenue": None,
        "net_income": None,
        "eps_diluted": None,
    }
    try:
        results = data.get("results")
        if not results or not isinstance(results, list) or len(results) == 0:
            return out

        latest = results[0]
        out["period"] = latest.get("fiscal_period") or latest.get("period_of_report_date")

        financials = latest.get("financials", {})

        # Revenue — income_statement.revenues
        income = financials.get("income_statement", {})
        revenues = income.get("revenues", {})
        if revenues.get("value") is not None:
            out["revenue"] = float(revenues["value"])

        # Net income
        net_income = income.get("net_income_loss", {})
        if net_income.get("value") is not None:
            out["net_income"] = float(net_income["value"])

        # EPS diluted — comprehensive_income or income_statement
        eps = income.get("diluted_earnings_per_share", {})
        if eps.get("value") is not None:
            out["eps_diluted"] = float(eps["value"])
    except Exception as exc:
        logger.warning("financial: earnings parse error — %s", exc)
    return out


def _build_ticker_summary(
    ticker: str,
    snapshot_data: dict[str, Any] | None,
    details_data: dict[str, Any] | None,
    history_data: dict[str, Any] | None,
    earnings_data: dict[str, Any] | None,
) -> str | None:
    """Combine all fetched data sources into a concise voice-friendly summary string."""
    lines: list[str] = []

    # --- Line 1: current price + daily change ---
    price_line = None
    if snapshot_data is not None:
        price_line = _parse_polygon_snapshot(snapshot_data, ticker)
    if price_line:
        lines.append(price_line)
    else:
        # Nothing useful — bail out entirely
        return None

    # --- Line 2: 52-week range + market cap ---
    meta_parts: list[str] = []

    history_parsed: dict[str, Any] = {}
    if history_data is not None:
        history_parsed = _parse_price_history(history_data)

    high = history_parsed.get("week52_high")
    low = history_parsed.get("week52_low")
    if high is not None and low is not None:
        meta_parts.append(f"52w range: ${low:,.2f} – ${high:,.2f}")

    details_parsed: dict[str, Any] = {}
    if details_data is not None:
        details_parsed = _parse_ticker_details(details_data)

    market_cap = details_parsed.get("market_cap")
    if market_cap:
        meta_parts.append(f"Market cap: {_format_large_number(market_cap)}")

    if meta_parts:
        lines.append(" | ".join(meta_parts))

    # --- Line 3: most recent earnings ---
    if earnings_data is not None:
        earnings_parsed = _parse_earnings(earnings_data)
        period = earnings_parsed.get("period")
        revenue = earnings_parsed.get("revenue")
        net_income = earnings_parsed.get("net_income")
        eps = earnings_parsed.get("eps_diluted")

        earnings_parts: list[str] = []
        if revenue is not None:
            earnings_parts.append(f"Revenue {_format_large_number(revenue)}")
        if net_income is not None:
            earnings_parts.append(f"Net income {_format_large_number(net_income)}")
        if eps is not None:
            earnings_parts.append(f"EPS ${eps:.2f} diluted")

        if earnings_parts:
            period_label = f"Last quarter ({period}): " if period else "Last quarter: "
            lines.append(period_label + ", ".join(earnings_parts))

    # --- Optional: 5-day change note ---
    five_day = history_parsed.get("five_day_change_pct")
    if five_day is not None:
        direction = "up" if five_day >= 0 else "down"
        lines.append(f"5-day change: {direction} {abs(five_day):.2f}%")

    return "\n".join(lines)


async def financial_data(
    entities: list[str],
    polygon_key: str | None,
) -> ContextPayload:
    """Fetch financial data for recognized ticker symbols.

    Returns a ContextPayload with formatted price information.
    Gracefully handles missing keys, invalid tickers, and API errors.
    """
    empty = ContextPayload(intent="financial_data", content="")

    if not entities:
        return empty

    # Identify tickers
    tickers = [e.strip().upper() for e in entities if _looks_like_ticker(e)]

    # Check for potential macro/FRED queries (non-ticker entities)
    non_tickers = [e for e in entities if not _looks_like_ticker(e)]
    has_macro_query = any(
        kw in " ".join(non_tickers).lower()
        for kw in ("gdp", "inflation", "interest rate", "unemployment", "fed", "macro")
    )

    lines: list[str] = []
    citations: list[Citation] = []

    # Fetch stock data
    if tickers and polygon_key:
        for ticker in tickers:
            # Run all three data fetches concurrently for each ticker
            snapshot_result, details_result, history_result, earnings_result = (
                await asyncio.gather(
                    _fetch_polygon_snapshot(ticker, polygon_key),
                    _fetch_ticker_details(ticker, polygon_key),
                    _fetch_price_history(ticker, polygon_key),
                    _fetch_earnings(ticker, polygon_key),
                    return_exceptions=True,
                )
            )

            # Treat exceptions the same as None (graceful skip)
            snapshot_data = snapshot_result if not isinstance(snapshot_result, Exception) else None
            details_data = details_result if not isinstance(details_result, Exception) else None
            history_data = history_result if not isinstance(history_result, Exception) else None
            earnings_data = earnings_result if not isinstance(earnings_result, Exception) else None

            summary = _build_ticker_summary(
                ticker, snapshot_data, details_data, history_data, earnings_data
            )
            if summary:
                lines.append(summary)
                citations.append(
                    Citation(
                        url=f"https://polygon.io/quote/{ticker}",
                        title=f"{ticker} stock data",
                        snippet=summary.split("\n")[0],  # first line as snippet
                    )
                )
    elif tickers and not polygon_key:
        lines.append(
            "Stock price data is unavailable — Polygon API key not configured."
        )

    # Handle macro queries
    if has_macro_query:
        lines.append(
            "For macroeconomic data (GDP, inflation, etc.), "
            "specific FRED series IDs are needed (e.g., GDP, CPIAUCSL, FEDFUNDS). "
            "Visit https://fred.stlouisfed.org for the latest data."
        )
        citations.append(
            Citation(
                url="https://fred.stlouisfed.org",
                title="FRED Economic Data",
                snippet="Federal Reserve Bank of St. Louis economic data repository.",
            )
        )

    if not lines:
        return empty

    content = "\n".join(lines)
    return ContextPayload(intent="financial_data", content=content, citations=citations)
