from __future__ import annotations

import logging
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


def _find_col(df: pd.DataFrame, *candidates: str) -> str | None:
    for c in candidates:
        if c in df.columns:
            return c
    return None


def fetch_earnings(ticker: str, quarters: int = 4) -> dict[str, Any]:
    """Latest quarterly earnings snapshot from AkShare.

    Uses stock_financial_us_analysis_indicator_em for summary metrics.

    Returns:
        {
            "latest_period", "revenue", "net_income", "eps",
            "yoy_revenue", "yoy_net_income",
            "history": [ {period, revenue, net_income, eps}, ... ]
        }
    {} on failure.
    """
    try:
        import akshare as ak

        df = ak.stock_financial_us_analysis_indicator_em(symbol=ticker, indicator="单季报")
    except Exception as exc:
        logger.warning("earnings %s failed: %s", ticker, exc)
        return {}

    if df is None or df.empty:
        return {}

    period_col = _find_col(df, "REPORT_DATE", "报告期", "报表日期")
    revenue_col = _find_col(df, "OPERATE_INCOME", "营业总收入", "营业收入", "营收")
    net_col = _find_col(df, "PARENT_HOLDER_NETPROFIT", "净利润", "归母净利润")
    eps_col = _find_col(df, "BASIC_EPS", "基本每股收益", "每股收益")
    yoy_rev_col = _find_col(df, "OPERATE_INCOME_YOY", "营收同比", "营业收入同比")
    yoy_net_col = _find_col(df, "PARENT_HOLDER_NETPROFIT_YOY", "净利润同比")

    if period_col:
        df = df.sort_values(period_col, ascending=False)
    df = df.head(quarters).reset_index(drop=True)

    def row_period(row: pd.Series) -> str:
        return str(row[period_col])[:10] if period_col else ""

    history = [
        {
            "period": row_period(row),
            "revenue": _as_float(row[revenue_col]) if revenue_col else None,
            "net_income": _as_float(row[net_col]) if net_col else None,
            "eps": _as_float(row[eps_col]) if eps_col else None,
        }
        for _, row in df.iterrows()
    ]

    latest = df.iloc[0] if not df.empty else None
    if latest is None:
        return {}

    return {
        "latest_period": row_period(latest),
        "revenue": _as_float(latest[revenue_col]) if revenue_col else None,
        "net_income": _as_float(latest[net_col]) if net_col else None,
        "eps": _as_float(latest[eps_col]) if eps_col else None,
        "yoy_revenue": _as_float(latest[yoy_rev_col]) if yoy_rev_col else None,
        "yoy_net_income": _as_float(latest[yoy_net_col]) if yoy_net_col else None,
        "history": history,
    }
