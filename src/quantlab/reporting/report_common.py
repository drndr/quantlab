from __future__ import annotations

"""Shared helpers for reporting modules.

Policy: keep this module *small* and dependency-light.
- No matplotlib.
- Pure formatting helpers + small dataclasses shared by multiple report generators.
"""

from dataclasses import dataclass
from html import escape
from pathlib import Path

import pandas as pd


def asset(name: str) -> str:
    """Inline local styles and scripts so reports also work from disk."""
    return Path(__file__).with_name(name).read_text(encoding="utf-8")


def tone(value: float) -> str:
    return "gain" if value > 0 else "loss" if value < 0 else ""


def report_page(
    *, title: str, kind: str, body: str, symbol: str = "", costs: list[tuple[str, str, str]] | None = None,
    css: str = "", script: str = "",
) -> str:
    costs_block = ""
    if costs:
        costs_block = f'<details class="card"><summary>Execution costs</summary>{costs_html(costs)}</details>'
    instrument = f'<span class="instrument">{escape(symbol)} <b>5m</b></span>' if symbol else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} · {escape(kind)} · Quantlab</title>
  <style>{css}{asset("report.css")}</style>
</head>
<body>
  <header><div class="wrap brand">
    <svg viewBox="0 0 32 32" aria-hidden="true"><path d="M3 23V13l6-4v14zm10 0V6l6-4v21zm10 0V11l6-4v16zM4 26h16l5 4H9z"/></svg>
    <strong>Quantlab</strong><span class="kind">{escape(kind)}</span>{instrument}
  </div></header>
  <main class="wrap">
    <h1>{escape(title)}</h1>
    {body}
    {costs_block}
  </main>
  <script>{asset("report.js")}{script}</script>
</body>
</html>
"""

# Styles for costs_html(); pages define --border and --muted.
COSTS_CSS = """
    .costs { margin-top: 12px; padding: 10px 14px; border: 1px solid var(--border); border-radius: 12px; font-size: 13px; }
    .costs-title { font-size: 11px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); margin-bottom: 6px; }
    .costs-row { display: grid; grid-template-columns: 120px max-content 1fr; gap: 12px; align-items: baseline; padding: 2px 0; }
    .costs-label, .costs-detail, .costs-foot { color: var(--muted); }
    .costs-detail { font-size: 12px; }
    .costs-foot { font-size: 12px; margin-top: 6px; }
    @media (max-width: 520px) { .costs-row { grid-template-columns: 1fr; gap: 0; padding: 4px 0; } }
"""


def costs_html(lines: list[tuple[str, str, str]], *, title: str = "Costs", foot: str = "") -> str:
    """A small table of what a run is charged: label, value in bold, detail."""
    rows = "".join(
        f"<div class='costs-row'><span class='costs-label'>{escape(label)}</span>"
        f"<b>{escape(value)}</b><span class='costs-detail'>{escape(detail)}</span></div>"
        for label, value, detail in lines
    )
    foot_html = f"<div class='costs-foot'>{escape(foot)}</div>" if foot else ""
    return f"<div class='costs'><div class='costs-title'>{escape(title)}</div>{rows}{foot_html}</div>"


@dataclass(frozen=True)
class PeriodRow:
    period: str
    pnl: float
    vs_bh: float
    max_drawdown: float
    sharpe: float
    sharpe_ci_lo: float
    sharpe_ci_hi: float
    win_rate: float
    avg_win: float
    avg_loss: float
    exposure: float
    n_trades: int
    start: str
    end: str


def safe_float(x) -> float:
    try:
        return float(x)
    except Exception:  # noqa: BLE001
        return float("nan")


def fmt_ts(ts: pd.Timestamp) -> str:
    """Compact timestamp for report tables.

    Prefer readability over full ISO. Drop timezone suffix like "+00:00".
    """
    try:
        ts = pd.to_datetime(ts)
        if getattr(ts, "tzinfo", None) is not None:
            ts = ts.tz_convert("UTC")
        return ts.strftime("%Y-%m-%d %H:%M")
    except Exception:  # noqa: BLE001
        return str(ts)
