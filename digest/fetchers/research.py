from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


def _as_float(value: Any) -> float | None:
    try:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return None
        return float(value)
    except Exception:
        return None


def fetch_research(ticker: str, lookback_days: int = 30, limit: int = 8) -> dict[str, Any]:
    """Pull sell-side analyst view from yfinance.

    Returns:
        {
            "price_target": {low, high, mean, median, current},
            "recent_actions": [
                {firm, action, from_grade, to_grade, date}
            ]
        }
    Missing sections become None / [].
    """
    try:
        import yfinance as yf

        tk = yf.Ticker(ticker)
    except Exception as exc:
        logger.warning("yfinance init %s failed: %s", ticker, exc)
        return {"price_target": None, "recent_actions": []}

    price_target: dict[str, float | None] | None = None
    try:
        pt = tk.analyst_price_targets  # dict on recent yfinance versions
        if isinstance(pt, dict) and pt:
            price_target = {
                "low": _as_float(pt.get("low")),
                "high": _as_float(pt.get("high")),
                "mean": _as_float(pt.get("mean")),
                "median": _as_float(pt.get("median")),
                "current": _as_float(pt.get("current")),
            }
    except Exception as exc:
        logger.warning("price_targets %s failed: %s", ticker, exc)

    recent_actions: list[dict[str, Any]] = []
    try:
        ud = tk.upgrades_downgrades
        if ud is not None and not ud.empty:
            df = ud.reset_index()
            date_col = "GradeDate" if "GradeDate" in df.columns else df.columns[0]
            cutoff = datetime.now(timezone.utc) - timedelta(days=lookback_days)
            df[date_col] = pd.to_datetime(df[date_col], utc=True, errors="coerce")
            df = df[df[date_col] >= cutoff].sort_values(date_col, ascending=False).head(limit)
            for _, row in df.iterrows():
                dt = row[date_col]
                recent_actions.append(
                    {
                        "firm": str(row.get("Firm", "")).strip(),
                        "action": str(row.get("Action", "")).strip(),
                        "from_grade": str(row.get("FromGrade", "")).strip(),
                        "to_grade": str(row.get("ToGrade", "")).strip(),
                        "date": dt.strftime("%Y-%m-%d") if pd.notna(dt) else "",
                    }
                )
    except Exception as exc:
        logger.warning("upgrades_downgrades %s failed: %s", ticker, exc)

    return {"price_target": price_target, "recent_actions": recent_actions}
