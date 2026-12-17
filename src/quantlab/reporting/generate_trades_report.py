"""Standalone trade analysis. Holdouts appear only in the per-period views."""

from __future__ import annotations

import math
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd

from ..engine.trades import agg_trade_table, build_trade_ledger, duration_bin, trade_summary
from .report_common import asset, fmt_ts, report_page, tone


_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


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
        label = f"{lo:.2f}% to {hi:.2f}% · {n:,} trade{'s' if n != 1 else ''}"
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


def _breakdown(frame: pd.DataFrame, key: str, heading: str, exclude=()) -> str:
    if frame.empty:
        return '<p class="empty">No trades to group.</p>'
    rows = []
    for r in frame.itertuples(index=False):
        group = getattr(r, key)
        marker = ' class="holdout"' if group in exclude else ""
        if not r.n_trades:
            rows.append(f'<tr{marker}><td>{escape(str(group))}</td><td>0</td><td>—</td><td>—</td><td>—</td><td>—</td></tr>')
            continue
        rows.append(f'<tr{marker}><td>{escape(str(group))}</td><td>{r.n_trades:,}</td>'
                    f'<td class="{tone(r.sum_pnl)}">{r.sum_pnl:,.2f}</td><td>{r.win_rate:.2%}</td>'
                    f'<td>{r.avg_return:.2%}</td><td>{r.avg_bars:,.2f}</td></tr>')
    return _table((heading, "Trades", "Net P&L ($)", "Win rate", "Avg return", "Avg bars"), rows)


def _ranked(trades: pd.DataFrame, *, gains: bool) -> str:
    heading = "Largest gains" if gains else "Largest losses"
    if trades.empty:
        return f'<p class="empty">No {"winning" if gains else "losing"} trades.</p>'
    rows = [
        f'<tr><td>{r.trade_id}</td><td class="{tone(r.pnl_net)}">{r.pnl_net:,.2f}</td>'
        f'<td>{r.trade_return:.2%}</td><td>{r.bars:,}</td>'
        f'<td>{fmt_ts(r.entry_time)}</td><td>{fmt_ts(r.exit_time)}</td></tr>'
        for r in trades.itertuples(index=False)
    ]
    table = _table(("ID", "Net P&L ($)", "Return", "Bars", "Entry", "Exit"), rows)
    return f'<div><h3>{heading}</h3>{table}</div>'


def _render_trades(
    title: str, symbol: str, scored: pd.DataFrame, by_period: pd.DataFrame,
    rankings: dict[str, tuple[pd.DataFrame, pd.DataFrame]], exclude: set[str], costs,
) -> str:
    stats = trade_summary(scored)
    pnl = stats["sum_pnl"]
    win_rate = f'{stats["win_rate"]:.2%}' if len(scored) else "—"
    bars = f'{stats["avg_bars"]:,.2f}' if len(scored) else "—"
    scored["month"] = pd.to_datetime(scored["entry_time"], utc=True).dt.month
    scored["duration"] = duration_bin(scored["bars"])
    months = agg_trade_table(scored, "month").sort_values("month")
    months["month"] = months["month"].map(lambda m: _MONTHS[m - 1])
    duration = agg_trade_table(scored, "duration")
    duration["duration"] = duration["duration"].astype(scored["duration"].dtype)
    duration = duration.sort_values("duration")
    legend = '<span class="note"><span class="legend">Holdouts</span> shown by period only</span>' if exclude else ""
    details = []
    for row in by_period.itertuples(index=False):
        badge = ' <span class="badge">Holdout</span>' if row.period in exclude else ""
        if not row.n_trades:
            details.append(f'<div class="card table-heading">{escape(row.period)}{badge} · No trades</div>')
            continue
        top, bottom = rankings[row.period]
        details.append(f"""<details class="card period">
          <summary>{escape(row.period)}{badge}
            <span class="note">{row.n_trades:,} trade{'s' if row.n_trades != 1 else ''} · {_money(row.sum_pnl)}</span>
          </summary>
          <div class="pair">{_ranked(top, gains=True)}{_ranked(bottom, gains=False)}</div>
        </details>""")
    body = f"""<dl class="card summary">
      <div><dt>Net P&amp;L</dt><dd class="{tone(pnl)}">{_money(pnl)}</dd></div>
      <div><dt>Trades</dt><dd>{stats["n_trades"]:,}</dd></div>
      <div><dt>Win rate</dt><dd>{win_rate}</dd></div>
      <div><dt>Avg bars per trade</dt><dd>{bars}</dd></div>
    </dl>
    <div class="pair">
      <section class="card">
        <div class="heading table-heading"><h2>Trade returns</h2><span class="note">Trade count</span></div>
        {_histogram(scored["trade_return"])}
      </section>
      <section class="card">
        <div class="heading table-heading"><h2>By period</h2>{legend}</div>
        {_breakdown(by_period, "period", "Period", exclude)}
      </section>
      <section class="card">
        <h2 class="table-heading">Holding duration</h2>
        {_breakdown(duration, "duration", "Bars")}
      </section>
      <section class="card">
        <h2 class="table-heading">Entry month</h2>
        {_breakdown(months, "month", "Month")}
      </section>
    </div>
    <div class="heading"><h2>Trades by period</h2><span class="note">Top 10 gains and losses · Times in UTC</span></div>
    <div class="periods">{''.join(details)}</div>"""
    return report_page(title=title, kind="Trade report", symbol=symbol, body=body,
                       costs=costs, css=asset("trades.css"))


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
    ledgers, summaries, rankings = [], [], {}
    for name, bt in periods.items():
        trades = build_trade_ledger(bt, pos_col=pos_col, returns_col=returns_col,
                                    equity_col=equity_col, costs_col=costs_col)
        summaries.append({"period": name, **trade_summary(trades)})
        if trades.empty:
            rankings[name] = (trades, trades)
            continue
        ledgers.append(trades.assign(period=name))
        pnl = trades["pnl_net"]
        rankings[name] = (trades[pnl > 0].nlargest(10, "pnl_net"), trades[pnl < 0].nsmallest(10, "pnl_net"))

    if not ledgers:
        page = report_page(title=title, kind="Trade report", symbol=symbol, costs=costs,
                           body='<p class="card table-heading">No trades in any period.</p>')
    else:
        exclude = set(score_exclude or [])
        all_trades = pd.concat(ledgers, ignore_index=True)
        scored = all_trades[~all_trades["period"].isin(exclude)].copy()
        page = _render_trades(title, symbol, scored, pd.DataFrame(summaries), rankings, exclude, costs)
    out_path.write_text(page, encoding="utf-8")
    return out_path
