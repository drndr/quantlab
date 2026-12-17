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
        <div><dt>Profitable months</dt><dd>{stats["profitable_months"]} / {stats["months"]}</dd></div>
        <div><dt>Longest losing streak</dt><dd>{stats["longest_losing_streak"]} trades</dd></div>
      </dl>
    </div>
    <p class="note">Each check subtracts the selected contribution separately, without replaying trades. Losing streaks reset each year.</p>"""


def _render(rows: list[PeriodMetrics], stats: dict, exclude: set[str], table_title: str) -> str:
    annual, heat, daily = [], [], []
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
        d = stats["daily"][r.period]
        daily.append(f"""{start}<td>{d["win_days"]}</td><td>{d["loss_days"]}</td><td>{number(d["ratio"], "×")}</td>
          <td>{_percent(d["p90_win"])}</td><td>{_percent(d["p10_loss"])}</td>
          <td>{_percent(d["top5_share"])}</td><td>{_percent(d["worst5_share"])}</td></tr>""")

    columns = ["Period", "PnL", "Buy & hold", "vs B&H", "Max DD", "Sharpe", "Sharpe CI",
               "Win Rate", "Avg Win", "Avg Loss", "Exposure%", "# Trades"]
    tails = ["Period", "Win days", "Loss days", "Win / loss", "P90 win", "P10 loss", "Top 5 share", "Worst 5 share"]
    legend = '<span class="note"><span class="legend">Holdouts</span> excluded from summaries</span>' if exclude else ""
    median, worst = stats["median_year"], stats["worst_year"]
    through = f' Last close {stats["through"]:%d %b %Y, %H:%M} UTC.' if stats["through"] is not None else ""
    return f"""<dl class="card summary">
      <div><dt>Profitable years</dt><dd>{stats["profitable_years"]} / {stats["years"]}</dd></div>
      <div><dt>Median annual return</dt><dd class="{tone(median)}">{_percent(median)}</dd></div>
      <div><dt>Worst annual return</dt><dd class="{tone(worst)}">{_percent(worst)}</dd></div>
      <div><dt>Best year’s share of profit</dt><dd>{_percent(stats["best_year_share"])}</dd></div>
    </dl>
    <section class="card">
      <div class="heading table-heading"><h2>Monthly returns</h2>{legend}</div>
      {_table("heatmap", ["Year", *_MONTHS, "Total"], heat, sortable=False)}
      <p class="note">Monthly equity changes include open positions and use the year’s starting capital. A dash means no data.{through}</p>
    </section>
    <section class="card">
      <div class="heading table-heading"><h2>{escape(table_title)}</h2><span class="note">Each year starts independently</span></div>
      {_table("perf-table", columns, annual)}
    </section>
    <section class="card">
      <div class="heading table-heading"><h2>Profit concentration</h2><span class="note">Tuning years only</span></div>
      {_concentration(stats)}
    </section>
    <details class="card">
      <summary>Daily gains and losses</summary>
      {_table("wl-table", tails, daily)}
      <p class="note">P90 and P10 show daily gains and losses at the 90th and 10th percentiles as a percentage of starting capital.
      The five best and worst days are measured against all winning and losing days respectively.</p>
    </details>"""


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
) -> Path:
    rows = period_metrics(periods, initial_capital, baseline_periods, equity_col=equity_col, returns_col=returns_col)
    exclude = set(score_exclude or [])
    body = _render(rows, robustness_metrics(rows, exclude), exclude, table_title)
    page = report_page(title=title, kind="Robustness report", symbol=symbol, body=body,
                       costs=costs, css=asset("robustness.css"))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8")
    return out_path
