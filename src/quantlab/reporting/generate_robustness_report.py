"""Standalone annual robustness report. All statistics come from the engine."""

from __future__ import annotations

from html import escape
from pathlib import Path

import pandas as pd

from ..engine.metrics import PeriodMetrics, period_metrics, robustness_metrics
from .report_common import asset, number, report_page, tone

_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def _percent(x: float) -> str:
    return number(x, "%")


def _money(x: float) -> str:
    return f"-${-x:,.2f}" if x < 0 else f"${x:,.2f}"


def _without(unit: str, count: int, value: float) -> str:
    label = f"best {count} {unit}s" if count > 1 else f"best {unit}"
    return f"<div><dt>Without {label}</dt><dd>{_money(value) if count else '—'}</dd></div>"


def _table(name: str, headers: list[str], rows: list[str], *, sortable: bool = True) -> str:
    cells = []
    for label in headers:
        kind = "text" if label in ("Period", "Sharpe CI") else "num"
        attr = f' data-sort="{kind}"' if sortable else ""
        cells.append(f"<th{attr}>{escape(label)}</th>")
    return f"""<div class="scroll">
      <table id="{name}">
        <thead><tr>{''.join(cells)}</tr></thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </div>"""


def _heat(value: float | None) -> str:
    if value is None:
        return '<td class="missing">—</td>'
    return f'<td class="{tone(value)}" style="--magnitude:{abs(value):.3f}">{_percent(value)}</td>'


def _concentration(stats: dict) -> str:
    if not stats["years"]:
        return '<p class="note table-heading">No tuning years available.</p>'
    year, month = stats["best_month"]
    best_month = f"{_MONTHS[month-1]} {escape(year)}"
    best_year = escape(stats["best_year"])
    trades, days = stats["top_trade_count"], stats["top_day_count"]
    return f"""<div class="checks">
      <dl>
        <div><dt>Sum of annual returns</dt><dd>{_percent(stats["sum_return"])}</dd></div>
        <div><dt>Without best year · {best_year}</dt><dd>{_percent(stats["without_best_year"])}</dd></div>
        <div><dt>Without best month · {best_month}</dt><dd>{_percent(stats["without_best_month"])}</dd></div>
      </dl>
      <dl>
        <div><dt>Net P&amp;L</dt><dd>{_money(stats["net_pnl"])}</dd></div>
        {_without("trade", trades, stats["pnl_without_best_trades"])}
        {_without("day", days, stats["pnl_without_best_days"])}
      </dl>
      <dl>
        <div><dt>Best year’s share of profit</dt><dd>{_percent(stats["best_year_share"])}</dd></div>
        <div><dt>Profitable months</dt><dd>{stats["profitable_months"]} / {stats["months"]}</dd></div>
        <div><dt>Longest losing streak</dt><dd>{stats["longest_losing_streak"]} trades</dd></div>
      </dl>
    </div>
    <p class="note">Each check subtracts the selected contribution separately, without replaying trades. Losing streaks reset each year.</p>"""


def _distribution(name: str, shift: dict, holdout: bool) -> str:
    badge = '<span class="badge">Holdout</span>' if holdout else ""
    title = f'<h3>{escape(name)}{badge}</h3>'
    if "histogram" not in shift:
        return f'<div class="chart">{title}<p class="note">All shifts give the same timing P&amp;L.</p></div>'
    counts, edges = shift["histogram"]
    width, peak = 480 / len(counts), max(counts)
    bars = []
    for i, count in enumerate(counts):
        if count:
            h = max(1, 100 * count / peak)
            bars.append(f'<rect x="{i*width:g}" y="{104-h:.2f}" width="{width-1:g}" height="{h:.2f}" rx="1">'
                        f'<title>{_money(edges[i])} to {_money(edges[i+1])} · {count:,} shifts</title></rect>')
    marker = 480 * (shift["actual"] - edges[0]) / (edges[-1] - edges[0])
    return f"""<div class="chart">
      <div class="heading">{title}<span>Beat <b>{shift["percentile"]:.1f}%</b> of shifts</span></div>
      <svg viewBox="-2 0 484 108" role="img" aria-label="Shifted timing distribution for {escape(name)}">
        {''.join(bars)}<path d="M{marker:.2f} 0v107" stroke="var(--gold)" stroke-width="2.5"/>
      </svg>
      <div class="heading note"><span>{_money(edges[0])}</span><span>{_money(edges[-1])}</span></div>
      <div class="heading"><span class="actual">Actual {_money(shift['actual'])}</span>
        <span class="note">Middle 90% &nbsp; {_money(shift['p5'])} to {_money(shift['p95'])}</span></div>
    </div>"""


def _shifts(shifts: dict | None, exclude: set[str]) -> str:
    if not shifts:
        return ""
    charts = "".join(_distribution(name, row, name in exclude) for name, row in shifts.items())
    return f"""
    <section class="card">
      <div class="heading table-heading"><h2>Position shifts</h2><span class="note">Continuous periods · Seed 42</span></div>
      <div class="charts shifts">{charts}</div>
      <p class="note">Each of 10,000 trials shifts the position sequence within each year, keeping average exposure fixed.
      The gold line marks actual gross timing P&amp;L. The percentage shows how often shifted positions earned less.</p>
    </section>"""


def _render(rows: list[PeriodMetrics], stats: dict, exclude: set[str], table_title: str, shifts: dict | None) -> str:
    annual, heat = [], []
    for r in rows:
        marker = ' class="holdout"' if r.period in exclude else ""
        start = f'<tr{marker}><td>{escape(r.period)}</td>'
        annual.append(f"""{start}
          <td class="{tone(r.pnl)}">{_percent(r.pnl)}</td><td>{_percent(r.benchmark)}</td>
          <td class="{tone(r.vs_bh)}">{number(r.vs_bh, " pp", signed=True)}</td>
          <td class="{tone(r.max_drawdown)}">{_percent(r.max_drawdown)}</td>
          <td>{number(r.sharpe)}</td><td>{number(r.sharpe_ci_lo)} / {number(r.sharpe_ci_hi)}</td>
          <td>{_percent(r.win_rate)}</td><td>{_percent(r.avg_win)}</td><td>{_percent(r.avg_loss)}</td>
          <td>{_percent(r.exposure)}</td><td>{r.n_trades}</td></tr>""")
        months = stats["monthly"][r.period]
        cells = "".join(_heat(months.get(i)) for i in range(1, 13))
        heat.append(f'{start}{cells}<td class="{tone(r.pnl)}">{_percent(r.pnl)}</td></tr>')

    columns = ["Period", "PnL", "Buy & hold", "vs B&H", "Max DD", "Sharpe", "Sharpe CI",
               "Win Rate", "Avg Win", "Avg Loss", "Exposure%", "# Trades"]
    legend = '<span class="note"><span class="legend">Holdouts</span> excluded from summaries</span>' if exclude else ""
    through = f' Last close {stats["through"]:%d %b %Y, %H:%M} UTC.' if stats["through"] is not None else ""
    return f"""<section class="card">
      <div class="heading table-heading"><h2>{escape(table_title)}</h2><span class="note">Each year starts independently</span></div>
      {_table("perf-table", columns, annual)}
    </section>
    <section class="card">
      <div class="heading table-heading"><h2>Monthly breakdown</h2>{legend}</div>
      {_table("heatmap", ["Year", *_MONTHS, "Total"], heat, sortable=False)}
      <p class="note">Each month shows the change in equity from the same yearly run, as a percentage of that year’s starting balance. A dash means no data.{through}</p>
    </section>
    <section class="card">
      <div class="heading table-heading"><h2>Profit concentration</h2><span class="note">Tuning years only</span></div>
      {_concentration(stats)}
    </section>{_shifts(shifts, exclude)}"""


def report_robustness(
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
    table_title: str = "Yearly breakdown",
    symbol: str = "",
    shifts: dict | None = None,
) -> Path:
    rows = period_metrics(periods, initial_capital, baseline_periods, equity_col=equity_col, returns_col=returns_col)
    exclude = set(score_exclude or [])
    body = _render(rows, robustness_metrics(rows, exclude), exclude, table_title, shifts)
    page = report_page(title=title, kind="Robustness report", symbol=symbol, body=body,
                       costs=costs, css=asset("robustness.css"))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8")
    return out_path
