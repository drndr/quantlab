from __future__ import annotations

import hashlib
import json
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd

from ..engine.metrics import drawdown_series, exposure_from_position, max_drawdown_percent, sharpe, sharpe_bootstrap
from ..engine.trades import build_trade_ledger, trade_summary
from .report_common import PeriodRow, asset, fmt_ts, report_page, tone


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

    rows: list[PeriodRow] = []
    curves: dict[str, list] = {}

    for name, bt in periods.items():
        if bt is None or len(bt) == 0:
            # Keep the slot so the page always shows all periods.
            rows.append(
                PeriodRow(
                    period=name,
                    pnl=float("nan"),
                    max_drawdown=float("nan"),
                    sharpe=float("nan"),
                    sharpe_ci_lo=float("nan"),
                    sharpe_ci_hi=float("nan"),
                    vs_bh=float("nan"),
                    win_rate=float("nan"),
                    avg_win=float("nan"),
                    avg_loss=float("nan"),
                    exposure=float("nan"),
                    n_trades=0,
                    start="",
                    end="",
                )
            )
            curves[name] = []
            continue
        if returns_col not in bt.columns or equity_col not in bt.columns:
            raise KeyError(f"Period {name!r} missing required columns")

        bt = bt.copy()
        bt.index = pd.to_datetime(bt.index)
        bt = bt.sort_index()

        eq = bt[equity_col].astype(float)

        cap0 = float(initial_capital[name] if isinstance(initial_capital, dict) else initial_capital)
        if cap0 <= 0:
            cap0 = float(eq.iloc[0]) if len(eq) else 1.0

        # Percent return for the period (relative to starting capital)
        pnl = (float(eq.iloc[-1]) / cap0 - 1.0) * 100.0

        vs_bh = float("nan")
        if baseline_periods is not None and name in baseline_periods:
            bh = baseline_periods.get(name)
            if bh is not None and len(bh) and equity_col in bh.columns:
                bh_eq = bh[equity_col].astype(float)
                bh_cap0 = cap0
                if bh_cap0 <= 0:
                    bh_cap0 = float(bh_eq.iloc[0]) if len(bh_eq) else 1.0
                bh_pnl = (float(bh_eq.iloc[-1]) / bh_cap0 - 1.0) * 100.0
                vs_bh = pnl - bh_pnl

        max_dd = max_drawdown_percent(eq)

        # Canonical Sharpe: computed on daily returns derived from equity.
        s = float(sharpe(eq))
        s_ci = sharpe_bootstrap(eq)
        s_lo = float(s_ci.get("lo", float("nan")))
        s_hi = float(s_ci.get("hi", float("nan")))
        # Trade stats: one definition, shared with the trades report (engine.trades.trade_summary).
        ts = trade_summary(build_trade_ledger(bt, returns_col=returns_col, equity_col=equity_col))
        trades = ts["n_trades"]
        wr = ts["win_rate"] * 100.0
        avg_win, avg_loss = ts["avg_win"] * 100.0, ts["avg_loss"] * 100.0

        exposure = float(exposure_from_position(bt, pos_col="position"))

        rows.append(
            PeriodRow(
                period=name,
                pnl=pnl,
                max_drawdown=max_dd,
                sharpe=s,
                sharpe_ci_lo=s_lo,
                sharpe_ci_hi=s_hi,
                vs_bh=vs_bh,
                win_rate=wr,
                avg_win=avg_win,
                avg_loss=avg_loss,
                exposure=exposure,
                n_trades=trades,
                start=fmt_ts(bt.index.min()),
                end=fmt_ts(bt.index.max()),
            )
        )

        curves[name] = _curve(eq)

    # Compute the summary before rounding any of the individual rows.
    exclude = set(score_exclude or [])
    scored = [r for r in rows if r.period not in exclude]
    returns = [r.pnl for r in scored if np.isfinite(r.pnl)]
    sharpes = [r.sharpe for r in scored if np.isfinite(r.sharpe)]
    summary = (
        sum(returns),
        min((r.max_drawdown for r in scored if np.isfinite(r.max_drawdown)), default=np.nan),
        float(np.mean(sharpes)) if sharpes else np.nan,
        sum(r.n_trades for r in scored),
    )
    html = _render_equity(title, symbol, rows, curves, summary, exclude, costs)
    out_path.write_text(html, encoding="utf-8")
    if save_preview:
        save_curves(out_path, curves)
    return out_path


def _number(value: float, suffix: str = "", *, signed: bool = False) -> str:
    if not np.isfinite(value):
        return "—"
    return (f"{value:+,.2f}" if signed else f"{value:,.2f}") + suffix


def _render_equity(
    title: str, symbol: str, rows: list[PeriodRow], curves: dict[str, list],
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
        ci = f"{_number(row.sharpe_ci_lo)} / {_number(row.sharpe_ci_hi)}"
        table.append(f"""<tr{' class="holdout"' if holdout else ''}>
          <td>{name}</td>
          <td class="{tone(row.pnl)}">{_number(row.pnl, "%")}</td>
          <td>{_number(row.vs_bh, "%", signed=True)}</td>
          <td class="{tone(row.max_drawdown)}">{_number(row.max_drawdown, "%")}</td>
          <td>{_number(row.sharpe)}</td><td>{ci}</td>
          <td>{_number(row.win_rate, "%")}</td><td>{_number(row.avg_win, "%")}</td>
          <td>{_number(row.avg_loss, "%")}</td><td>{_number(row.exposure, "%")}</td>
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
      <div><dt>Sum of returns</dt><dd class="{tone(total)}">{_number(total, "%", signed=True)}</dd></div>
      <div><dt>Worst drawdown</dt><dd class="{tone(worst)}">{_number(worst, "%")}</dd></div>
      <div><dt>Average Sharpe</dt><dd>{_number(average)}</dd></div>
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
