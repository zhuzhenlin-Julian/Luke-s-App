from __future__ import annotations

import logging
from functools import lru_cache
from typing import Optional

logger = logging.getLogger(__name__)


def normalize(ticker: str) -> str:
    return ticker.strip().upper()


@lru_cache(maxsize=1)
def _us_spot_map() -> dict[str, str]:
    """Map plain ticker -> East Money 'market.code' form (e.g. 'AAPL' -> '105.AAPL').

    Cached for process lifetime. On failure returns {} and the caller
    falls back to a simple 105.<ticker> guess.
    """
    try:
        import akshare as ak

        df = ak.stock_us_spot_em()
    except Exception as exc:  # pragma: no cover - network path
        logger.warning("stock_us_spot_em failed: %s", exc)
        return {}

    mapping: dict[str, str] = {}
    code_col = "代码" if "代码" in df.columns else None
    if not code_col:
        return {}
    for raw in df[code_col].dropna().astype(str):
        if "." not in raw:
            continue
        _, tkr = raw.split(".", 1)
        mapping[tkr.upper()] = raw
    return mapping


def market_code(ticker: str) -> str:
    t = normalize(ticker)
    mapping = _us_spot_map()
    if t in mapping:
        return mapping[t]
    return f"105.{t}"


def sina_symbol(ticker: str) -> str:
    """Sina-style symbol for ak.stock_us_daily, e.g. 'AAPL' or 'gb_aapl'."""
    return normalize(ticker)
