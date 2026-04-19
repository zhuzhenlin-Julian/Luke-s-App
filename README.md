# US Stock Morning Digest

A minimal daily morning digest for a personal US-equity watchlist.
Pulls quotes, recent news, sell-side analyst views, and earnings via
[AkShare](https://akshare.akfamily.xyz/) and
[yfinance](https://github.com/ranaroussi/yfinance); renders an HTML
report; optionally delivers it by Gmail SMTP.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env           # fill in Gmail SMTP (see below)
# edit config/watchlist.yaml to taste

python -m digest
```

Output lands in `reports/YYYY-MM-DD.html` and `.md`. If SMTP env vars
are set the digest is also emailed; otherwise it just prints the path.

## Gmail SMTP setup

Gmail requires an **App Password** (not your account password):

1. Turn on 2-Step Verification at <https://myaccount.google.com/security>.
2. Visit <https://myaccount.google.com/apppasswords>, create an
   app password labeled e.g. `us-digest`.
3. Copy the 16-character code into `SMTP_PASSWORD` in `.env`.
4. Use port `465` (SSL) — the default in `.env.example`.

## Watchlist

Edit `config/watchlist.yaml`. Each entry is `{ticker, name}`; ETFs work
the same as single stocks (use their ticker). Example: `AAPL`, `MSFT`,
`NVDA`, `SPY`, `QQQ`.

## Schedule with cron

Pre-market at 07:30 America/New_York, weekdays:

```cron
30 7 * * 1-5 cd /path/to/Luke-s-App && /path/to/.venv/bin/python -m digest >> run.log 2>&1
```

## Known limitations

- AkShare's US news endpoint is Chinese-source (East Money). Swap to
  `yfinance.Ticker.news` in `digest/fetchers/news.py` if you prefer
  English headlines.
- `yfinance` relies on Yahoo Finance's unofficial endpoints; one-time
  failures per section are tolerated and the rest of the report still
  ships.
- MVP focuses on the "morning" angle — previous close + overnight news,
  not intraday data.

## Layout

```
digest/
├── __main__.py      # entry point
├── config.py        # YAML + .env loader
├── symbols.py       # ticker → market code cache
├── fetchers/        # quotes / news / research / earnings
├── renderer.py      # Jinja2 HTML + Markdown
├── mailer.py        # Gmail SMTP_SSL
└── templates/digest.html.j2
```
