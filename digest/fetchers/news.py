from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

import pandas as pd

from ..symbols import market_code

logger = logging.getLogger(__name__)


def _parse_dt(value: Any) -> datetime | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return pd.to_datetime(value).to_pydatetime()
    except Exception:
        return None


def fetch_news(ticker: str, lookback_days: int = 3, limit: int = 10) -> list[dict[str, Any]]:
    """Return recent East Money news items for a ticker.

    Each item: {title, datetime, source, url}. Empty list on failure.
    """
    try:
        import akshare as ak

        df = ak.stock_news_em(symbol=market_code(ticker))
    except Exception as exc:
        logger.warning("news %s failed: %s", ticker, exc)
        return []

    if df is None or df.empty:
        return []

    cols = {c: c for c in df.columns}
    title_col = next((cols[c] for c in ("新闻标题", "标题", "title") if c in cols), None)
    time_col = next((cols[c] for c in ("发布时间", "时间", "datetime") if c in cols), None)
    source_col = next((cols[c] for c in ("文章来源", "来源", "source") if c in cols), None)
    url_col = next((cols[c] for c in ("新闻链接", "链接", "url") if c in cols), None)
    if not title_col:
        return []

    cutoff = datetime.now() - timedelta(days=lookback_days)
    items: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        dt = _parse_dt(row[time_col]) if time_col else None
        if dt is not None and dt < cutoff:
            continue
        items.append(
            {
                "title": str(row[title_col]).strip(),
                "datetime": dt.strftime("%Y-%m-%d %H:%M") if dt else "",
                "source": str(row[source_col]).strip() if source_col else "",
                "url": str(row[url_col]).strip() if url_col else "",
            }
        )
        if len(items) >= limit:
            break
    return items
