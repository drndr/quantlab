from __future__ import annotations

import hashlib
import json
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd

from ..engine.metrics import PeriodMetrics, drawdown_series, performance_summary, period_metrics
from .report_common import asset, number, report_page, tone


def report_hash(path: Path) -> str:
    """Tie the preview to the saved HTML, independent of Git line endings."""
    return hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()


def _curve(equity: pd.Series) -> list:
    """UTC seconds, equity and drawdown %. Measure risk before sampling for display."""
    values = equity.to_numpy(dtype=float)
    if not len(values) or not np.isfinite(values).all() or values[0] <= 0:
        return []
    dd = drawdown_series(equity).to_numpy() * 100
    # Keep both ends and the extremes of each bucket, including intraday troughs.
    keep = {0, len(values) - 1}
    step = (len(values) + 319) // 320
    for i in range(0, len(values), step):
        part = values[i:i + step]
        keep.update((i + part.argmax(), i + part.argmin(), i + dd[i:i + step].argmin()))
    return [[int(equity.index[i].timestamp()), round(float(values[i]), 2), round(float(dd[i]), 3)]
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
    curves = {r.period: _curve(r.equity) for r in rows}
    exclude = set(score_exclude or [])
    summary = performance_summary([r for r in rows if r.period not in exclude])
    html = _render_equity(title, symbol, rows, curves, summary, exclude, costs)
    out_path.write_text(html, encoding="utf-8")
    if save_preview:
        save_curves(out_path, curves)
    return out_path


def _render_equity(
    title: str, symbol: str, rows: list[PeriodMetrics], curves: dict[str, list],
    summary: tuple[float, float, float, int], exclude: set[str], costs: list[tuple[str, str, str]] | None,
) -> str:
    total, worst, average, trades = summary
    legend = '<span class="note"><span class="legend">Holdouts</span> excluded from summary</span>' if exclude else ""
    columns = ("Period", "PnL", "vs B&H", "Max DD", "Sharpe", "Sharpe CI", "Win Rate",
               "Avg Win", "Avg Loss", "Exposure%", "# Trades")
    headers = "".join(
        f'<th data-sort="{"text" if key in ("Period", "Sharpe CI") else "num"}">{escape(key)}</th>'
        for key in columns
    )
    table, cards = [], []
    for i, row in enumerate(rows):
        name = escape(row.period)
        holdout = row.period in exclude
        badge = ' <span class="badge">Holdout</span>' if holdout else ""
        ci = f"{number(row.sharpe_ci_lo)} / {number(row.sharpe_ci_hi)}"
        table.append(f"""<tr{' class="holdout"' if holdout else ''}>
          <td>{name}</td>
          <td class="{tone(row.pnl)}">{number(row.pnl, "%")}</td>
          <td>{number(row.vs_bh, "%", signed=True)}</td>
          <td class="{tone(row.max_drawdown)}">{number(row.max_drawdown, "%")}</td>
          <td>{number(row.sharpe)}</td><td>{ci}</td>
          <td>{number(row.win_rate, "%")}</td><td>{number(row.avg_win, "%")}</td>
          <td>{number(row.avg_loss, "%")}</td><td>{number(row.exposure, "%")}</td>
          <td>{row.n_trades}</td>
        </tr>""")
        points = curves[row.period]
        end = f'<span class="note">Final equity <b>${points[-1][1]:,.2f}</b></span>' if points else ""
        data = json.dumps(points, allow_nan=False, separators=(",", ":"))
        cards.append(f"""<article class="card chart">
          <div class="heading"><h3>{name}{badge}</h3>{end}</div>
          <div class="canvas" id="period-{i}" data-points="{data}"></div>
        </article>""")

    body = f"""<dl class="card summary">
      <div><dt>Sum of returns</dt><dd class="{tone(total)}">{number(total, "%", signed=True)}</dd></div>
      <div><dt>Worst drawdown</dt><dd class="{tone(worst)}">{number(worst, "%")}</dd></div>
      <div><dt>Average Sharpe</dt><dd>{number(average)}</dd></div>
      <div><dt>Trades</dt><dd>{trades:,}</dd></div>
    </dl>
    <section class="card">
      <div class="heading table-heading"><h2>Performance by period</h2>{legend}</div>
      <div class="scroll">
        <table id="perf-table">
          <thead><tr>{headers}</tr></thead>
          <tbody>{''.join(table)}</tbody>
        </table>
      </div>
    </section>
    <div class="heading"><h2>Equity curves</h2><span class="note">Hover, tap or use arrow keys to inspect sampled bars</span></div>
    <div class="charts">{''.join(cards)}</div>"""
    script = asset("curve.js") + """
for (const chart of document.querySelectorAll(".canvas")) {
  const title = chart.previousElementSibling.querySelector("h3");
  const points = JSON.parse(chart.dataset.points);
  if (points.length) showCurve(chart, points, title.innerText, !!title.querySelector(".badge"));
  else chart.innerHTML = '<p class="empty">No equity data for this period.</p>';
}
"""
    return report_page(title=title, kind="Equity report", symbol=symbol, body=body,
                       costs=costs, css=asset("curve.css"), script=script)
