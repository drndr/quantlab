from __future__ import annotations

"""Shared helpers for reporting modules.

Policy: keep this module *small* and dependency-light.
- No matplotlib.
- Pure formatting helpers shared by multiple report generators.
"""

import math
from html import escape
from pathlib import Path

import pandas as pd

ALL_YEARS = "All years"


def period_badge(name: str, excluded: bool) -> str:
    if not excluded:
        return ""
    label = "Continuous · Includes holdouts" if name == ALL_YEARS else "Holdout"
    return f' <span class="badge">{label}</span>'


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
        costs_block = f'\n    <details class="card"><summary>Execution costs</summary>{costs_html(costs)}</details>'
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
    {body}{costs_block}
  </main>
  <script>{asset("report.js")}{script}</script>
</body>
</html>
"""


def number(value: float, suffix: str = "", *, signed: bool = False) -> str:
    if not math.isfinite(value):
        return "—"
    return (f"{value:+,.2f}" if signed else f"{value:,.2f}") + suffix


def costs_html(lines: list[tuple[str, str, str]], *, title: str = "Costs", foot: str = "") -> str:
    """A small table of what a run is charged: label, value in bold, detail."""
    rows = "".join(
        f"<div class='costs-row'><span class='costs-label'>{escape(label)}</span>"
        f"<b>{escape(value)}</b><span class='costs-detail'>{escape(detail)}</span></div>"
        for label, value, detail in lines
    )
    foot_html = f"<div class='costs-foot'>{escape(foot)}</div>" if foot else ""
    return f"<div class='costs'><div class='costs-title'>{escape(title)}</div>{rows}{foot_html}</div>"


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
