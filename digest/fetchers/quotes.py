from __future__ import annotations

import logging
from typing import Any

from ..symbols import sina_symbol

logger = logging.getLogger(__name__)


def _pct(curr: float, prev: float) -> float | None:
    if prev in (0, None) or curr is None:
        return None
    return (curr - prev) / prev * 100.0


def fetch_quote(ticker: str, lookback_days: int = 5) -> dict[str, Any]:
    """Return recent OHLCV + latest snapshot for a US ticker.

    Schema:
        {
            "last_close", "prev_close", "open", "high", "low",
            "pct_chg", "volume", "date",
            "recent": [ {date, open, high, low, close, volume}, ... ]
        }
    Returns {} on failure.
    """
    try:
        import akshare as ak

        df = ak.stock_us_daily(symbol=sina_symbol(ticker), adjust="qfq")
    except Exception as exc:
        logger.warning("quotes %s failed: %s", ticker, exc)
        return {}

    if df is None or df.empty:
        return {}

    df = df.tail(max(lookback_days, 2)).reset_index(drop=True)
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) >= 2 else latest

    recent = [
        {
            "date": str(row["date"]),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "volume": int(row["volume"]) if row.get("volume") is not None else None,
        }
        for _, row in df.iterrows()
    ]

    return {
        "date": str(latest["date"]),
        "last_close": float(latest["close"]),
        "prev_close": float(prev["close"]),
        "open": float(latest["open"]),
        "high": float(latest["high"]),
        "low": float(latest["low"]),
        "volume": int(latest["volume"]) if latest.get("volume") is not None else None,
        "pct_chg": _pct(float(latest["close"]), float(prev["close"])),
        "recent": recent,
    }
