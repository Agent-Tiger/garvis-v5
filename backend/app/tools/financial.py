import asyncio
import logging
import re
from typing import Any

import httpx

from app.tools.normalizer import Citation, ContextPayload

logger = logging.getLogger(__name__)

_POLYGON_SNAPSHOT_URL = (
    "https://api.polygon.io/v2/snapshot/locale/us/markets/stocks/tickers/{ticker}"
)
_FRED_GDP_URL = (
    "https://fred.stlouisfed.org/graph/fredgraph.json?id=GDP"
)

# Regex for valid stock ticker: 1-5 uppercase letters, optionally a class suffix like .A
_TICKER_RE = re.compile(r"^[A-Z]{1,5}$")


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
        tasks = [_fetch_polygon_snapshot(t, polygon_key) for t in tickers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for ticker, result in zip(tickers, results):
            if isinstance(result, Exception) or result is None:
                continue
            summary = _parse_polygon_snapshot(result, ticker)
            if summary:
                lines.append(summary)
                citations.append(
                    Citation(
                        url=f"https://polygon.io/quote/{ticker}",
                        title=f"{ticker} stock data",
                        snippet=summary,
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
