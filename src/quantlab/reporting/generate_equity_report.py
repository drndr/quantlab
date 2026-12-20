from __future__ import annotations

import hashlib
import json
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd

from ..engine.metrics import (
    PeriodMetrics, drawdown_episodes, drawdown_series, longest_underwater_days, max_drawdown_dollars, period_metrics,
)
from .report_common import ALL_YEARS, asset, fmt_ts, number, period_badge, report_page, tone


def report_hash(path: Path) -> str:
    """Tie the preview to the saved HTML, independent of Git line endings."""
    return hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()


def equity_curve(equity: pd.Series) -> list:
    """UTC seconds, equity, drawdown % and drawdown dollars, measured before sampling."""
    values = equity.to_numpy(dtype=float)
    if not len(values) or not np.isfinite(values).all() or values[0] <= 0:
        return []
    dd = drawdown_series(equity).to_numpy() * 100
    # Keep both ends and the extremes of each bucket, including intraday troughs.
    dollars = values - np.maximum.accumulate(values)
    keep = {0, len(values) - 1, dollars.argmin()}
    step = (len(values) + 319) // 320
    for i in range(0, len(values), step):
        part = values[i:i + step]
        keep.update((i + part.argmax(), i + part.argmin(), i + dd[i:i + step].argmin()))
    return [[int(equity.index[i].timestamp()), round(float(values[i]), 2), round(float(dd[i]), 3), round(float(dollars[i]), 2)]
            for i in sorted(keep)]


def save_curves(report: Path, curves: dict[str, list]) -> None:
    payload = {"report": report_hash(report), "curves": curves}
    report.with_suffix(".curves.json").write_text(
        json.dumps(payload, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )


def report_periods_equity_only(
    *,
    periods: dict[str, pd.DataFrame],
    out_path: str | Path,
    title: str,
    initial_capital: float | dict[str, float],
    returns_col: str = "returns_net",
    equity_col: str = "equity",
    baseline_periods: dict[str, pd.DataFrame] | None = None,
    score_exclude: list[str] | set[str] | None = None,
    costs: list[tuple[str, str, str]] | None = None,
    symbol: str = "",
    save_preview: bool = False,
) -> Path:
    """Write an offline equity report. The Explorer also stores the same samples next to it."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = period_metrics(periods, initial_capital, baseline_periods, equity_col=equity_col, returns_col=returns_col)
    curves = {r.period: equity_curve(r.equity) for r in rows}
    exclude = set(score_exclude or [])
    benchmarks = {}
    for row in rows:
        bh = row.benchmark_equity
        if baseline_periods is not periods and bh is not None and bh.index.equals(row.equity.index):
            points = equity_curve(bh)
            if points:
                benchmarks[row.period] = points
    html = _render_equity(title, symbol, rows, curves, benchmarks, exclude, costs)
    out_path.write_text(html, encoding="utf-8")
    if save_preview:
        save_curves(out_path, curves)
    return out_path


def _episode_rows(name: str, episodes: list[dict], holdout: bool) -> str:
    marker = ' class="holdout"' if holdout else ""
    if not episodes:
        return f'<tr{marker}><td>{name}</td><td colspan="5" class="note">No drawdowns</td></tr>'
    rows = []
    for ep in episodes:
        recovery = fmt_ts(ep["recovery"]) if ep["recovery"] is not None else "Unrecovered"
        hours = ep["underwater_hours"]
        duration = f"{hours / 24:.1f} d" if hours >= 24 else f"{hours:.1f} h"
        rows.append(f"""<tr{marker}><td>{name}</td>
          <td class="loss">{number(ep["drawdown_percent"], "%")}</td>
          <td>{fmt_ts(ep["peak"])}</td><td>{fmt_ts(ep["trough"])}</td>
          <td>{recovery}</td><td>{duration}</td></tr>""")
    return "".join(rows)


def _render_equity(
    title: str, symbol: str, rows: list[PeriodMetrics], curves: dict[str, list],
    benchmarks: dict[str, list], exclude: set[str], costs: list[tuple[str, str, str]] | None,
) -> str:
    legend = '<span class="note"><span class="legend">Holdouts</span> excluded from tuning</span>' if exclude else ""
    columns = ("Period", "PnL", "Buy & hold", "vs B&H", "Max DD", "Max DD ($)", "Sharpe", "Sharpe CI", "Exposure%")
    headers = "".join(
        f'<th data-sort="{"text" if key == "Period" else "num"}">{escape(key)}</th>' for key in columns
    )
    # Additional metrics for the Explorer overview.
    headers += "<th hidden>Win Rate</th><th hidden># Trades</th><th hidden>Final equity</th><th hidden>Costs</th><th hidden>Underwater</th>"
    table, cards, drawdowns = [], [], []
    for i, row in enumerate(rows):
        name = escape(row.period)
        holdout = row.period in exclude
        badge = period_badge(row.period, holdout)
        dollar_dd = max_drawdown_dollars(row.equity)
        final = number(row.equity.iloc[-1]) if not row.equity.empty else "—"
        ci = f"{number(row.sharpe_ci_lo)} / {number(row.sharpe_ci_hi)}"
        table.append(f"""<tr{' class="holdout"' if holdout else ''}>
          <td>{name}</td>
          <td class="{tone(row.pnl)}">{number(row.pnl, "%")}</td>
          <td>{number(row.benchmark, "%")}</td>
          <td class="{tone(row.vs_bh)}">{number(row.vs_bh, " pp", signed=True)}</td>
          <td class="{tone(row.max_drawdown)}">{number(row.max_drawdown, "%")}</td>
          <td class="{tone(dollar_dd)}">{number(dollar_dd)}</td>
          <td>{number(row.sharpe)}</td><td>{ci}</td><td>{number(row.exposure, "%")}</td>
          <td hidden>{number(row.win_rate, "%")}</td><td hidden>{row.n_trades}</td>
          <td hidden>{final}</td><td hidden>{number(row.total_costs)}</td>
          <td hidden>{number(longest_underwater_days(row.equity), " d")}</td>
        </tr>""")
        points = curves[row.period]
        end = f'<span class="note">Final equity <b>${points[-1][1]:,.2f}</b></span>' if points else ""
        band = ""
        if points:
            episodes = drawdown_episodes(row.equity, top=3)
            drawdowns.append(f"<tbody>{_episode_rows(name, episodes, holdout)}</tbody>")
            if episodes:
                worst = episodes[0]
                start, stop = row.equity.index[[0, -1]]
                left = (worst["peak"] - start) / (stop - start)
                width = (worst["trough"] - worst["peak"]) / (stop - start)
                band = f' style="--peak:{left:.5%};--decline:{width:.5%}"'
        data = json.dumps(points, allow_nan=False, separators=(",", ":"))
        benchmark = json.dumps(benchmarks.get(row.period), allow_nan=False, separators=(",", ":"))
        wide = " continuous" if row.period == ALL_YEARS else ""
        cards.append(f"""<article class="card chart{wide}">
          <div class="heading"><h3>{name}{badge}</h3>{end}</div>
          <div class="canvas" id="period-{i}" data-points="{data}" data-benchmark="{benchmark}"{band}></div>
        </article>""")

    through = max((r.equity.index[-1] for r in rows if not r.equity.empty), default=None)
    last = f'Last close {through:%d %b %Y, %H:%M} UTC' if through is not None else ""
    toggle = ('<label class="benchmark"><input type="checkbox" id="benchmark">Buy &amp; hold</label>'
              if benchmarks else "")
    body = f"""<section class="card">
      <div class="heading table-heading"><h2>Performance by period</h2>{legend}</div>
      <div class="scroll">
        <table id="perf-table">
          <thead><tr>{headers}</tr></thead>
          <tbody>{''.join(table)}</tbody>
        </table>
      </div>
    </section>
    <div class="heading"><h2>Equity curves</h2>
      <div class="keys note"><span>Worst percentage drawdown · peak to trough</span>{toggle}</div>
    </div>
    <div class="charts">{''.join(cards)}</div>
    <div class="heading note"><span>Hover, tap or use arrow keys to inspect sampled bars</span><span>{last}</span></div>
    <section class="card">
      <div class="heading table-heading"><h2>Drawdown episodes</h2>
        <span class="note">Three deepest per period · Times in UTC</span>
      </div>
      <div class="scroll">
        <table id="episodes">
          <thead><tr><th>Period</th><th>Depth</th><th>Peak</th><th>Trough</th><th>Recovery</th><th>Underwater</th></tr></thead>
          {''.join(drawdowns)}
        </table>
      </div>
    </section>"""
    script = asset("curve.js") + """
const toggle = document.getElementById("benchmark");
function draw() {
  for (const chart of document.querySelectorAll(".canvas")) {
    const title = chart.previousElementSibling.querySelector("h3");
    const points = JSON.parse(chart.dataset.points);
    const second = toggle?.checked && JSON.parse(chart.dataset.benchmark);
    chart.replaceChildren();
    if (points.length) showCurve(chart, points, title.innerText, !!title.querySelector(".badge"), second);
    else chart.innerHTML = '<p class="empty">No equity data for this period.</p>';
  }
}
if (toggle) toggle.onchange = draw;
draw();
"""
    return report_page(title=title, kind="Equity report", symbol=symbol, body=body,
                       costs=costs, css=asset("curve.css") + asset("equity.css"), script=script)
