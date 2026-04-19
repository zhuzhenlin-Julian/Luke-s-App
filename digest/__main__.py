from __future__ import annotations

import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import Config, load_config
from .fetchers import fetch_earnings, fetch_news, fetch_quote, fetch_research
from .mailer import send
from .renderer import render_html, render_markdown

logger = logging.getLogger("digest")


def _build_item(item, cfg: Config) -> dict:
    ticker, name = item.ticker, item.name

    def _safe(fn, label, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            logger.warning("%s for %s failed: %s", label, ticker, exc)
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        f_quote = pool.submit(_safe, fetch_quote, "quote", ticker, cfg.lookback.quotes)
        f_news = pool.submit(_safe, fetch_news, "news", ticker, cfg.lookback.news)
        f_research = pool.submit(_safe, fetch_research, "research", ticker, cfg.lookback.research)
        f_earnings = pool.submit(
            _safe, fetch_earnings, "earnings", ticker, cfg.lookback.earnings_quarters
        )

    return {
        "ticker": ticker,
        "name": name,
        "quote": f_quote.result() or {},
        "news": f_news.result() or [],
        "research": f_research.result() or {"price_target": None, "recent_actions": []},
        "earnings": f_earnings.result() or {},
    }


def build_report(cfg: Config) -> dict:
    tz = ZoneInfo(cfg.delivery.timezone)
    now = datetime.now(tz)

    with ThreadPoolExecutor(max_workers=min(8, max(2, len(cfg.watchlist)))) as pool:
        items = list(pool.map(lambda it: _build_item(it, cfg), cfg.watchlist))

    return {
        "subject_prefix": cfg.delivery.subject_prefix,
        "today": now.strftime("%Y-%m-%d"),
        "timezone": cfg.delivery.timezone,
        "generated_at": now.strftime("%Y-%m-%d %H:%M %Z"),
        "subject": f"{cfg.delivery.subject_prefix} {now.strftime('%Y-%m-%d')}",
        "items": items,
    }


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    cfg = load_config()
    if not cfg.watchlist:
        logger.error("watchlist is empty; edit config/watchlist.yaml")
        return 2

    context = build_report(cfg)
    html = render_html(context)
    plain = render_markdown(context)

    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)
    html_path = reports_dir / f"{context['today']}.html"
    md_path = reports_dir / f"{context['today']}.md"
    html_path.write_text(html, encoding="utf-8")
    md_path.write_text(plain, encoding="utf-8")
    logger.info("wrote %s and %s", html_path, md_path)

    if cfg.smtp.ready:
        try:
            send(context["subject"], html, plain, cfg.smtp)
        except Exception as exc:
            logger.error("SMTP send failed: %s", exc)
            return 1
    else:
        logger.info("SMTP env vars not set; skipping email send")

    return 0


if __name__ == "__main__":
    sys.exit(main())
