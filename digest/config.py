from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import yaml
from dotenv import load_dotenv


@dataclass
class WatchItem:
    ticker: str
    name: str


@dataclass
class Lookback:
    quotes: int = 5
    news: int = 3
    research: int = 30
    earnings_quarters: int = 4


@dataclass
class Delivery:
    subject_prefix: str = "[US Morning Digest]"
    timezone: str = "America/New_York"


@dataclass
class SMTPConfig:
    host: Optional[str] = None
    port: int = 465
    user: Optional[str] = None
    password: Optional[str] = None
    mail_from: Optional[str] = None
    mail_to: List[str] = field(default_factory=list)

    @property
    def ready(self) -> bool:
        return all([self.host, self.user, self.password, self.mail_from, self.mail_to])


@dataclass
class Config:
    watchlist: List[WatchItem]
    lookback: Lookback
    delivery: Delivery
    smtp: SMTPConfig


def load_config(path: str | Path = "config/watchlist.yaml") -> Config:
    load_dotenv()
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))

    watchlist = [WatchItem(**item) for item in raw.get("watchlist", [])]
    lookback = Lookback(**(raw.get("lookback_days") or {}))
    delivery = Delivery(**(raw.get("delivery") or {}))

    mail_to_raw = os.getenv("MAIL_TO", "")
    smtp = SMTPConfig(
        host=os.getenv("SMTP_HOST"),
        port=int(os.getenv("SMTP_PORT", "465")),
        user=os.getenv("SMTP_USER"),
        password=os.getenv("SMTP_PASSWORD"),
        mail_from=os.getenv("MAIL_FROM"),
        mail_to=[a.strip() for a in mail_to_raw.split(",") if a.strip()],
    )

    return Config(watchlist=watchlist, lookback=lookback, delivery=delivery, smtp=smtp)
