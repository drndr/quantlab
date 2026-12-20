"""Standalone trade analysis. Holdouts appear only in the per-period views."""

from __future__ import annotations

import math
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd

from ..engine.trades import agg_trade_table, build_trade_ledger, duration_bin, trade_summary
from .report_common import ALL_YEARS, asset, fmt_ts, number, period_badge, report_page, tone


def _histogram(returns: pd.Series) -> str:
    values = returns.to_numpy(dtype=float)
    values = values[np.isfinite(values)] * 100
    if not len(values):
        return '<p class="empty">No returns to display.</p>'

    counts, edges = np.histogram(values, bins=70)

    # Choose round tick steps while keeping the original bin resolution.
    def step(span: float) -> float:
        unit = 10 ** math.floor(math.log10(span / 4))
        return next(n * unit for n in (1, 2, 2.5, 5, 10) if n * unit >= span / 4)

    dy = math.ceil(step(counts.max()))
    high = math.ceil(counts.max() / dy) * dy
    parts = ['<div class="histogram" role="group" aria-label="Trade count by return">']
    for y in range(0, high + 1, dy):
        parts.append(f'<div class="level" style="bottom:{100*y/high:g}%"><span>{y:,}</span></div>')
    span = edges[-1] - edges[0]
    dx = step(span)
    for i in range(math.ceil(edges[0] / dx), math.floor(edges[-1] / dx) + 1):
        left = 100 * (i * dx - edges[0]) / span
        parts.append(f'<div class="tick" style="left:{left:g}%"><span>{i*dx:g}%</span></div>')
    for n, lo, hi in zip(counts, edges, edges[1:]):
        if not n:
            parts.append('<div></div>')
            continue
        label = f"{lo:.2f}% to {hi:.2f}% · {_count(n)}"
        tone = "loss" if hi <= 0 else "gain" if lo >= 0 else ""
        parts.append(f'<div class="bin {tone}" tabindex="-1" role="img" aria-label="{label}">'
                     f'<i style="height:{100*n/high:g}%"></i></div>')
    return "".join(parts) + "</div>"


def _table(headers: tuple[str, ...], rows: list[str]) -> str:
    heads = []
    for i, label in enumerate(headers):
        sort = "text" if label in ("Entry", "Exit") else "num"
        attr = f' data-sort="{sort}"' if i or label == "ID" else ""
        heads.append(f"<th{attr}>{escape(label)}</th>")
    return (f'<div class="scroll"><table><thead><tr>{"".join(heads)}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def _money(value: float) -> str:
    return f"-${-value:,.2f}" if value < 0 else f"${value:,.2f}"


def _count(n: int) -> str:
    return f"{n:,} trade{'s' if n != 1 else ''}"


def _duration(bars: float) -> str:
    """Format five-minute trading bars, excluding market closures."""
    if not math.isfinite(bars):
        return "—"
    hours, minutes = divmod(round(bars * 5), 60)
    if not hours:
        return f"{minutes}m"
    return f"{hours:,}h" + (f" {minutes}m" if minutes else "")


def _period_row(name: str, stats: dict, holdout: bool) -> str:
    marker = ' class="holdout"' if holdout else ""
    pf = stats["profit_factor"]
    factor = '<td data-value="Infinity">∞</td>' if math.isinf(pf) else f"<td>{number(pf)}</td>"
    return f"""<tr{marker}><td>{escape(name)}</td><td>{stats['n_trades']:,}</td>
      <td class="{tone(stats['sum_pnl'])}">{number(stats['sum_pnl'])}</td>
      <td>{number(stats['win_rate'] * 100, '%')}</td>
      <td>{number(stats['avg_win'] * 100, '%')}</td><td>{number(stats['avg_loss'] * 100, '%')}</td>
      <td class="{tone(stats['avg_pnl'])}">{number(stats['avg_pnl'])}</td>{factor}
      <td data-value="{stats['avg_bars']}">{_duration(stats['avg_bars'])}</td></tr>"""


def _duration_chart(trades: pd.DataFrame) -> str:
    grouped = trades.assign(duration=duration_bin(trades["bars"]))
    buckets = agg_trade_table(grouped, "duration")
    buckets["duration"] = buckets["duration"].astype(grouped["duration"].dtype)
    scale = buckets["sum_pnl"].abs().max() or 1
    rows = []
    for r in buckets.sort_values("duration").itertuples(index=False):
        width = 50 * abs(r.sum_pnl) / scale
        bar = f'<i style="width:{width:.4f}%"></i>' if width else ""
        rows.append(f"""<tr><td>{r.duration}</td>
          <td class="bar {tone(r.sum_pnl)}">{bar}</td>
          <td class="{tone(r.sum_pnl)}">{number(r.sum_pnl)}</td>
          <td>{r.n_trades:,}</td><td>{r.win_rate:.1%}</td></tr>""")
    return f"""<table class="duration">
      <thead><tr><th>Bars</th><th colspan="2">Net P&amp;L ($)</th><th>Trades</th><th>Win rate</th></tr></thead>
      <tbody>{''.join(rows)}</tbody></table>"""


def _ranked(trades: pd.DataFrame, *, gains: bool) -> str:
    pnl = trades["pnl_net"]
    top = trades[pnl > 0].nlargest(10, "pnl_net") if gains else trades[pnl < 0].nsmallest(10, "pnl_net")
    if top.empty:
        return f'<p class="empty">No {"winning" if gains else "losing"} trades.</p>'
    rows = [
        f'<tr><td>{r.trade_id}</td><td class="{tone(r.pnl_net)}">{r.pnl_net:,.2f}</td>'
        f'<td>{r.trade_return:.2%}</td><td>{number(r.costs_total)}</td>'
        f'<td data-value="{r.bars}" title="{r.bars:,} bars">{_duration(r.bars)}</td>'
        f'<td>{fmt_ts(r.entry_time)}</td><td>{"Open" if r.open else fmt_ts(r.exit_time)}</td></tr>'
        for r in top.itertuples(index=False)
    ]
    table = _table(("ID", "Net P&L ($)", "Return", "Costs ($)", "Held", "Entry", "Exit"), rows)
    return f'<div><h3>Largest {"gains" if gains else "losses"}</h3>{table}</div>'


def _render_trades(title: str, symbol: str, ledgers: dict[str, pd.DataFrame], exclude: set[str], costs) -> str:
    rows, details = [], []
    for name, trades in ledgers.items():
        stats = trade_summary(trades)
        rows.append(_period_row(name, stats, name in exclude))
        if trades.empty:
            continue
        badge = period_badge(name, name in exclude)
        details.append(f"""<details class="card period">
          <summary>{escape(name)}{badge}
            <span class="note">{_count(len(trades))} · {_money(stats['sum_pnl'])}</span>
          </summary>
          <div class="pair">{_ranked(trades, gains=True)}{_ranked(trades, gains=False)}</div>
        </details>""")

    columns = ("Period", "Trades", "Net P&L ($)", "Win rate", "Avg win", "Avg loss",
               "Expectancy ($)", "Profit factor", "Avg held")
    legend = '<span class="note"><span class="legend">Holdouts</span> excluded from tuning</span>' if exclude else ""
    views = [(name, trades) for name, trades in ledgers.items() if not trades.empty]
    tuning = [trades for name, trades in views if name not in exclude]
    if len(tuning) > 1:
        views.insert(0, ("All tuning", pd.concat(tuning, ignore_index=True)))
    buttons, charts = [], []
    for i, (name, trades) in enumerate(views):
        label = "Continuous · Includes holdouts" if name == ALL_YEARS else "Holdout"
        marker = f' class="legend" title="{label}"' if name in exclude else ""
        buttons.append(f'<button{marker} aria-pressed="{"false" if i else "true"}">{escape(name)}</button>')
        charts.append(f"""<div class="pair charts"{" hidden" if i else ""}>
          <section class="card distribution">
            <div class="heading table-heading"><h3>Trade returns</h3><span class="note">{_count(len(trades))}</span></div>
            {_histogram(trades["trade_return"])}
          </section>
          <section class="card">
            <div class="heading table-heading"><h3>Holding duration</h3><span class="note">5 min bars</span></div>
            {_duration_chart(trades)}
          </section>
        </div>""")

    body = f"""<section class="card stats">
      <div class="heading table-heading"><h2>Trade statistics by period</h2>{legend}</div>
      {_table(columns, rows)}
    </section>
    <div class="heading"><h2>Trade breakdown</h2>
      <div class="switch" role="group" aria-label="Chart period">{''.join(buttons)}</div>
    </div>
    {''.join(charts)}
    <div class="heading"><h2>Largest gains and losses</h2><span class="note">Top 10 each · Trading time held · Times in UTC</span></div>
    <div class="periods">{''.join(details)}</div>"""
    script = """
const periods = document.querySelectorAll(".switch button");
const charts = document.querySelectorAll(".charts");
periods.forEach((button, i) => button.onclick = () => {
  periods.forEach((option, j) => {
    option.setAttribute("aria-pressed", i === j);
    charts[j].hidden = i !== j;
  });
});
"""
    return report_page(title=title, kind="Trade report", symbol=symbol, body=body,
                       costs=costs, css=asset("trades.css"), script=script)


def report_periods_trades_html(
    *,
    periods: dict[str, pd.DataFrame],
    out_path: str | Path,
    title: str = "Trade breakdown",
    pos_col: str = "position",
    returns_col: str = "returns_net",
    equity_col: str = "equity",
    costs_col: str = "costs",
    score_exclude: list[str] | set[str] | None = None,
    costs: list[tuple[str, str, str]] | None = None,
    symbol: str = "",
) -> Path:
    """Write the standalone report using the canonical ledger for each period."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ledgers = {
        name: build_trade_ledger(bt, pos_col=pos_col, returns_col=returns_col,
                                 equity_col=equity_col, costs_col=costs_col)
        for name, bt in periods.items()
    }
    if any(len(trades) for trades in ledgers.values()):
        page = _render_trades(title, symbol, ledgers, set(score_exclude or []), costs)
    else:
        page = report_page(title=title, kind="Trade report", symbol=symbol, costs=costs,
                           body='<p class="card table-heading">No trades in any period.</p>')
    out_path.write_text(page, encoding="utf-8")
    return out_path
