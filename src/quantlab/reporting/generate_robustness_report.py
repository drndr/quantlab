"""Standalone annual robustness report. All statistics come from the engine."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

import pandas as pd

from ..engine.backtest import STOP_OUT_LEVEL
from ..engine.metrics import PeriodMetrics, period_metrics, robustness_metrics
from .generate_equity_report import equity_curve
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


def _start_section(starts: dict) -> str:
    rows = starts["rows"]
    title = '<h2>Start date sensitivity</h2>'
    if not rows:
        return f'<section class="card table-heading">{title}<p class="note">Requires 12 months of history.</p></section>'
    badge = '<span class="badge">Includes holdouts</span>' if starts["holdouts"] else ""
    end = pd.Timestamp(starts["through"])
    survived = sum(r["survived"] for r in rows)
    profitable = sum(r["pnl"] > 0 for r in rows)
    breached = sum(r["dd"] < -20 for r in rows)
    rule = (f"Survival requires positive equity and margin level above {STOP_OUT_LEVEL:.0%} at every bar (including 5m intrabar lows/highs). "
            "Forced liquidation is not simulated." if starts["leveraged"] else
            "Survival requires positive equity at every bar (including 5m intrabar lows). Buy &amp; hold is unlevered.")
    metrics = {"pnl": "Net P&L", "sharpe": "Sharpe", "dd": "Max DD (%)",
               "dollars": "Max DD ($)", "minimum": "Min equity"}
    buttons = "".join(f'<button type="button" data-key="{k}">{escape(label)}</button>'
                      for k, label in metrics.items())
    data = json.dumps(rows, separators=(",", ":"), allow_nan=False)
    return f"""
    <section class="card starts" id="start-sensitivity">
      <div class="heading table-heading">
        <div>{title}{badge}</div>
        <span class="note">{len(rows)} monthly starts · {_money(starts["capital"])} each · Ends {end:%d %b %Y} UTC</span>
      </div>
      <div class="start-options" role="group" aria-label="Chart metric">{buttons}</div>
      <dl class="summary">
        <div><dt>Median</dt><dd id="start-median"></dd></div>
        <div><dt>Worst <span id="worst-month"></span></dt><dd id="start-worst"></dd></div>
        <div><dt>Profitable starts</dt><dd>{profitable / len(rows):.1%}</dd></div>
        <div><dt>Drawdown over 20%</dt><dd>{breached / len(rows):.1%}</dd></div>
        <div><dt>Survived</dt><dd>{survived} / {len(rows)}</dd></div>
      </dl>
      <div class="canvas"><div class="plot" id="start-plot" data-starts='{escape(data, quote=True)}'
        role="slider" tabindex="0" aria-valuemin="0" aria-valuemax="{len(rows)-1}"></div></div>
      <div id="start-detail"></div>
      <p class="note">Each month starts a fresh account after indicator warm-up. Runs overlap, last at least
      12 months and share the same end date. Earlier starts have more time to earn or lose money.
      {rule} Excluded from scoring.</p>
    </section>"""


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


def _feed_section(stats: dict) -> str:
    duka, ic = stats["rows"]
    dates = duka.equity.index
    fields = [
        ("Net return", "pnl", "%"), ("Max drawdown", "max_drawdown", "%"),
        ("Sharpe", "sharpe", ""), ("Trades", "n_trades", "count"),
        ("Exposure", "exposure", "%"), ("Total costs", "total_costs", "$"),
    ]

    def cell(value, unit, delta=False):
        if unit == "count":
            return f"{value:+,}" if delta and value else f"{value:,}"
        if unit == "":
            if pd.isna(value):
                return "—"
            return f"{value:+.3f}" if delta and round(value, 3) else f"{value:.3f}"
        if unit == "$":
            return ("+" if delta and round(value, 2) > 0 else "") + _money(round(value, 2))
        return number(value, " pp" if delta else "%", signed=delta and round(value, 2) != 0)

    rows = [
        f"<tr><td>{label}</td><td>{cell(getattr(duka, key), unit)}</td>"
        f"<td>{cell(getattr(ic, key), unit)}</td><td>{cell(stats['delta'][key], unit, True)}</td></tr>"
        for label, key, unit in fields
    ]
    curves = json.dumps([equity_curve(r.equity) for r in (duka, ic)], separators=(",", ":"))
    corr = stats["correlation"]
    return f"""
    <section class="card feeds">
      <div class="heading table-heading">
        <h2>Feed comparison <span class="badge">{escape(stats['period'])} holdout</span></h2>
        <span class="note">{dates[0]:%d %b %Y} – {dates[-1]:%d %b %Y} UTC · {stats['warmup']} days of warm-up</span>
      </div>
      <div class="feed-body">
        <div class="chart">
          <div class="heading note"><span>Dukascopy <b>{_money(duka.equity.iloc[-1])}</b></span>
            <span>IC Markets Demo <b>{_money(ic.equity.iloc[-1])}</b></span></div>
          <div class="canvas" id="feed-curve" data-curves='{curves}'></div>
        </div>
        {_table("feed-table", ["Metric", "Dukascopy", "IC Markets", "IC − Duka"], rows, sortable=False)}
      </div>
      <dl class="summary">
        <div><dt>Position agreement</dt><dd>{_percent(stats['agreement'])}</dd></div>
        <div><dt>Active agreement</dt><dd>{_percent(stats['active_agreement'])}</dd></div>
        <div><dt>5m price change correlation</dt><dd>{f'{corr:.5f}' if pd.notna(corr) else '—'}</dd></div>
        <div><dt>Shared bar coverage</dt><dd>{_percent(stats['coverage'])}</dd></div>
      </dl>
      <p class="note">Each run uses its own bars, identical cost settings and no forced liquidation.
      Agreement measures matching position sizes at shared closes. Active agreement excludes bars when both are flat.<br>
      {stats['shared']:,} shared 5m bars · {stats['duka_only']:,} only on Dukascopy ·
      {stats['ic_only']:,} only on {escape(stats['server'])} · Excluded from scoring</p>
    </section>"""


def _feed_script() -> str:
    return """
const feedChart = document.getElementById("feed-curve");
const [duka, ic] = JSON.parse(feedChart.dataset.curves);
showCurve(feedChart, duka, "Dukascopy and IC Markets Demo", false, ic);
"""


def _render(rows: list[PeriodMetrics], stats: dict, exclude: set[str], table_title: str) -> str:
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
    </section>"""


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
    feeds: dict | None = None,
    starts: dict | None = None,
) -> Path:
    rows = period_metrics(periods, initial_capital, baseline_periods, equity_col=equity_col, returns_col=returns_col)
    exclude = set(score_exclude or [])
    body = _render(rows, robustness_metrics(rows, exclude), exclude, table_title)
    script = asset("curve.js") if feeds or starts else ""
    if starts:
        body += _start_section(starts)
        if starts["rows"]:
            script += asset("starts.js")
    body += _shifts(shifts, exclude)
    if feeds:
        body += _feed_section(feeds)
        script += _feed_script()
    page = report_page(title=title, kind="Robustness report", symbol=symbol, body=body,
                       costs=costs, css=asset("robustness.css") + (asset("curve.css") if script else ""),
                       script=script)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8")
    return out_path
