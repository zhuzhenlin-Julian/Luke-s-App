from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

_TEMPLATE_DIR = Path(__file__).parent / "templates"
_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATE_DIR)),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


def render_html(context: dict[str, Any]) -> str:
    return _env.get_template("digest.html.j2").render(**context)


def render_markdown(context: dict[str, Any]) -> str:
    """Minimal plaintext/markdown fallback for multipart emails."""
    lines: list[str] = []
    lines.append(f"# {context['subject_prefix']} {context['today']}")
    lines.append(f"_Timezone: {context['timezone']} · Generated {context['generated_at']}_")
    lines.append("")

    for item in context["items"]:
        q = item["quote"]
        head = f"## {item['ticker']} — {item['name']}"
        if q and q.get("pct_chg") is not None:
            head += f"  ({q['last_close']:.2f}, {q['pct_chg']:+.2f}%)"
        lines.append(head)

        lines.append("**Quote**")
        if q:
            for bar in q["recent"]:
                vol = f"{bar['volume']:,}" if bar.get("volume") else "-"
                lines.append(
                    f"- {bar['date']}: O {bar['open']:.2f} H {bar['high']:.2f} "
                    f"L {bar['low']:.2f} C {bar['close']:.2f} Vol {vol}"
                )
        else:
            lines.append("- No data")

        lines.append("")
        lines.append("**News**")
        if item["news"]:
            for n in item["news"]:
                tail = f" ({n['source']} {n['datetime']})".rstrip()
                if n.get("url"):
                    lines.append(f"- [{n['title']}]({n['url']}){tail}")
                else:
                    lines.append(f"- {n['title']}{tail}")
        else:
            lines.append("- No data")

        lines.append("")
        lines.append("**Analyst View**")
        r = item["research"]
        if r.get("price_target"):
            pt = r["price_target"]
            fields = []
            for k in ("current", "mean", "median", "low", "high"):
                v = pt.get(k)
                fields.append(f"{k} {v:.2f}" if v else f"{k} -")
            lines.append("- Price target: " + ", ".join(fields))
        for a in r.get("recent_actions", []):
            grade = f"({a['from_grade'] or '-'} → {a['to_grade'] or '-'})" if (a.get("from_grade") or a.get("to_grade")) else ""
            lines.append(f"- {a['firm']}: {a.get('action') or '-'} {grade} — {a['date']}")
        if not r.get("price_target") and not r.get("recent_actions"):
            lines.append("- No data")

        lines.append("")
        lines.append("**Earnings**")
        e = item["earnings"]
        if e:
            def _fmt_big(v: Any) -> str:
                return f"{v:,.0f}" if isinstance(v, (int, float)) else "-"

            def _fmt_pct(v: Any) -> str:
                return f"{v:+.2f}%" if isinstance(v, (int, float)) else "-"

            def _fmt_eps(v: Any) -> str:
                return f"{v:.2f}" if isinstance(v, (int, float)) else "-"

            lines.append(
                f"- Period {e.get('latest_period') or '-'} · "
                f"Revenue {_fmt_big(e.get('revenue'))} · "
                f"Net {_fmt_big(e.get('net_income'))} · "
                f"EPS {_fmt_eps(e.get('eps'))}"
            )
            lines.append(
                f"- YoY: Revenue {_fmt_pct(e.get('yoy_revenue'))} · "
                f"Net {_fmt_pct(e.get('yoy_net_income'))}"
            )
        else:
            lines.append("- No data")

        lines.append("")

    lines.append("_Sources: AkShare, Yahoo Finance (via yfinance)._")
    return "\n".join(lines)
