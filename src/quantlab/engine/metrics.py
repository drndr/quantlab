from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from .backtest import STOP_OUT_LEVEL, intrabar_equity_low, margin_levels
from .trades import build_trade_ledger, trade_concentration, trade_summary, trade_windows

if TYPE_CHECKING:
    from ..strategies.base import BacktestConfig


def _to_series(x) -> pd.Series:
    if isinstance(x, pd.Series):
        return x
    if isinstance(x, (pd.DataFrame,)):
        raise TypeError("Expected 1D series-like, got DataFrame")
    return pd.Series(x)


TRADING_DAY_TZ = "America/New_York"
TRADING_DAY_ROLLOVER_HOUR = 17  # 17:00 New York (matches engine/swap.py)


def trading_day_index(
    index: pd.DatetimeIndex,
    *,
    tz: str | None = TRADING_DAY_TZ,
    rollover_hour: int = TRADING_DAY_ROLLOVER_HOUR,
) -> pd.DatetimeIndex:
    """Map close-stamped bar timestamps to their normalized trading-day date.

    When ``rollover_hour > 0`` (default: 17:00 New York), bars closing at or before
    ``rollover_hour`` end that trading day, and bars after it belong to the next day.
    Pass ``rollover_hour=0`` for midnight calendar-day grouping in ``tz``.
    """
    if not (0 <= rollover_hour <= 23):
        raise ValueError(f"rollover_hour must be in 0..23, got {rollover_hour}")
    idx = pd.to_datetime(index)
    if tz is not None:
        idx = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
    if rollover_hour == 0:
        local = idx.tz_convert(tz).tz_localize(None) if tz is not None else idx
        return local.normalize()
    end = idx - pd.Timedelta(1, "ns")
    local = end.tz_convert(tz).tz_localize(None) if tz is not None else end
    return (local + pd.Timedelta(hours=24 - rollover_hour)).normalize()


def trading_day_closes(
    series,
    *,
    tz: str | None = TRADING_DAY_TZ,
    rollover_hour: int = TRADING_DAY_ROLLOVER_HOUR,
) -> pd.Series:
    """Aggregate an intraday series to one closing value per trading day."""
    e = _to_series(series).dropna().astype(float)
    if e.empty:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    if not isinstance(e.index, (pd.DatetimeIndex,)):
        raise TypeError("series must be indexed by timestamps (DatetimeIndex)")

    e = e.sort_index()
    day = trading_day_index(e.index, tz=tz, rollover_hour=rollover_hour)
    return e.groupby(day, sort=True).last()


def daily_returns_from_equity(
    equity,
    *,
    tz: str | None = TRADING_DAY_TZ,
    rollover_hour: int = TRADING_DAY_ROLLOVER_HOUR,
) -> pd.Series:
    """Compute daily close-to-close returns from an intraday equity curve.

    This is the canonical return series for Sharpe in Quantlab.

    Notes
    -----
    - By default, groups close-stamped bars into New York 17:00 trading days
      (matching the daily rollover in ``engine/swap.py``): bars closing at or
      before 17:00 NY end that trading day, and bars after 17:00 NY (including
      Sunday's reopen) belong to the next trading day.
    - Pass ``rollover_hour=0`` for midnight calendar-day grouping in ``tz``.
    """
    return trading_day_closes(equity, tz=tz, rollover_hour=rollover_hour).pct_change().dropna()


def sharpe(
    equity,
    *,
    annual_days: int = 252,
    tz: str | None = TRADING_DAY_TZ,
) -> float:
    """Annualized Sharpe ratio computed on **daily** returns.

    Canonical definition in this codebase:
      1) Aggregate equity to NY 17:00 trading-day closes
      2) Compute daily returns (close-to-close)
      3) Sharpe = sqrt(252) * mean(daily_ret) / std(daily_ret)

    This intentionally avoids intraday annualization debates.
    """
    r = daily_returns_from_equity(equity, tz=tz)
    return sharpe_from_returns(r, annual_days=annual_days)


def sharpe_from_returns(
    r: pd.Series,
    *,
    annual_days: int = 252,
) -> float:
    """Annualized Sharpe from a 1D return series."""
    r = _to_series(r).dropna().astype(float)
    if r.empty:
        return float("nan")

    mu = float(r.mean())
    sig = float(r.std(ddof=1))
    if sig == 0.0 or not np.isfinite(sig):
        return float("nan")

    return float(np.sqrt(float(annual_days)) * mu / sig)


def sharpe_bootstrap(
    equity,
    *,
    n_boot: int = 2000,
    ci: float = 0.95,
    block_size: int = 21,
    annual_days: int = 252,
    tz: str | None = TRADING_DAY_TZ,
    seed: int | None = 42,
) -> dict[str, float | int]:
    """Block-bootstrap CI for annualized Sharpe (daily equity returns).

    Uses a circular block bootstrap on the *daily* returns derived from equity.

    Returns keys:
      point, lo, hi, ci, n_boot, block_size
    """
    r = daily_returns_from_equity(equity, tz=tz)
    r = r.dropna().astype(float)

    out: dict[str, float | int] = {
        "point": float("nan"),
        "lo": float("nan"),
        "hi": float("nan"),
        "ci": float(ci),
        "n_boot": int(n_boot),
        "block_size": int(block_size),
    }

    if len(r) < max(5, 2 * int(block_size)):
        return out

    values = r.to_numpy(dtype=float)
    n = int(values.shape[0])
    bs = int(block_size)
    n_blocks = int(np.ceil(n / bs))

    rng = np.random.default_rng(seed)
    sharpes = np.empty(int(n_boot), dtype=float)

    for i in range(int(n_boot)):
        starts = rng.integers(0, n, size=n_blocks)
        idx = np.concatenate([((np.arange(s, s + bs) % n)) for s in starts])[:n]
        sample = values[idx]
        sharpes[i] = sharpe_from_returns(sample, annual_days=annual_days)

    sharpes = sharpes[np.isfinite(sharpes)]
    if sharpes.size == 0:
        return out

    alpha = (1.0 - float(ci)) / 2.0
    out["point"] = float(sharpe_from_returns(values, annual_days=annual_days))
    out["lo"] = float(np.percentile(sharpes, 100.0 * alpha))
    out["hi"] = float(np.percentile(sharpes, 100.0 * (1.0 - alpha)))
    return out


def drawdown_series(equity) -> pd.Series:
    """Fraction below the running equity peak at each observed bar."""
    e = _to_series(equity).dropna()
    return e / e.cummax() - 1.0


def max_drawdown(equity) -> float:
    """Worst decline from a running equity peak, as a fraction (e.g. -0.25)."""
    dd = drawdown_series(equity)
    return float(dd.min()) if not dd.empty else float("nan")


def max_drawdown_percent(equity) -> float:
    """Worst decline as a percentage (e.g. -25.0 for a 25% loss from peak)."""
    return max_drawdown(equity) * 100.0


def max_drawdown_dollars(equity: pd.Series) -> float:
    """Largest dollar loss from a preceding peak, independent of the percentage trough."""
    return float((equity - equity.cummax()).min())


def start_metrics(
    frame: pd.DataFrame,
    prices: pd.Series,
    capital: float,
    leverage: float | None,
    *,
    low: pd.Series | None = None,
    high: pd.Series | None = None,
) -> dict:
    """One fresh account. Check stop-out at closes and (when provided) intrabar lows/highs without simulating liquidation."""
    equity = frame["equity"]
    px = prices.loc[frame.index].to_numpy(dtype=float)
    eq_arr = equity.to_numpy(dtype=float)
    units = frame["contract_units"].to_numpy(dtype=float)
    swap = frame["swap"].to_numpy(dtype=float) if "swap" in frame else None
    lo = None if low is None else low.reindex(frame.index).fillna(prices.loc[frame.index]).to_numpy(dtype=float)
    hi = None if high is None else high.reindex(frame.index).fillna(prices.loc[frame.index]).to_numpy(dtype=float)
    eq_low = intrabar_equity_low(px, eq_arr, units, low=lo, high=hi, swap=swap)
    minimum = float(eq_low.min())
    survived = minimum > 0
    if leverage is not None:
        levels = margin_levels(px, eq_arr, units, leverage, low=lo, high=hi, swap=swap)
        survived = survived and bool((levels > STOP_OUT_LEVEL).all())
    ratio = sharpe(equity)
    return {
        "pnl": float(equity.iloc[-1] - capital),
        "sharpe": ratio if np.isfinite(ratio) else None,
        "dd": max_drawdown_percent(equity),
        "dollars": max_drawdown_dollars(equity),
        "minimum": minimum,
        "survived": survived,
    }


def longest_underwater_days(equity: pd.Series) -> float:
    """Longest peak-to-recovery interval in calendar days, including unfinished declines."""
    if equity.empty:
        return np.nan
    below = (equity < equity.cummax()).to_numpy()
    starts, ends = np.flatnonzero(np.diff(np.r_[False, below, False])).reshape(-1, 2).T
    if not len(starts):
        return 0.0
    end = equity.index[np.minimum(ends, len(equity) - 1)]
    return float((end - equity.index[starts - 1]).max() / pd.Timedelta(days=1))


def drawdown_episodes(equity: pd.Series, top: int) -> list[dict]:
    """Rank uninterrupted runs below peak by depth, earliest first on ties."""
    idx = equity.index
    if equity.empty or not np.isfinite(equity).all() or equity.iloc[0] <= 0:
        raise ValueError("Expected finite equity starting above zero")
    if not isinstance(idx, pd.DatetimeIndex) or not idx.is_monotonic_increasing or not idx.is_unique:
        raise ValueError("Expected unique, increasing bar timestamps")
    if top < 1:
        raise ValueError("top must be positive")

    dd = drawdown_series(equity).to_numpy()
    # Each pair delimits [first underwater bar, first recovered bar).
    edges = np.flatnonzero(np.diff(np.r_[False, dd < 0, False])).reshape(-1, 2)
    spans = [(start - 1, start + dd[start:end].argmin(), end) for start, end in edges]
    episodes = []
    for p, t, end in sorted(spans, key=lambda span: dd[span[1]])[:top]:
        peak, trough = idx[p], idx[t]
        recovery = idx[end] if end < len(idx) else None
        until = recovery if recovery is not None else idx[-1]
        episodes.append({
            "peak": peak, "trough": trough, "recovery": recovery,
            "peak_equity": float(equity.iloc[p]), "trough_equity": float(equity.iloc[t]),
            "drawdown_percent": float(dd[t]) * 100,
            "decline_hours": (trough - peak).total_seconds() / 3600,
            "recovery_hours": None if recovery is None else (recovery - trough).total_seconds() / 3600,
            "underwater_hours": (until - peak).total_seconds() / 3600,
        })
    return episodes


def attribute_window(window: pd.DataFrame, config: BacktestConfig) -> dict:
    """The first close is the opening balance. Include bookings on the last close."""
    booked = window.iloc[1:]
    turnover = window["lots"].diff().abs().iloc[1:].sum(skipna=False)
    commission = turnover * config.fee_per_lot
    spread = turnover * config.spread_per_lot
    swap = booked["swap"].sum(skipna=False)
    net = booked["pnl"].sum(skipna=False)
    gross = net + booked["costs"].sum(skipna=False) + swap
    start, end = window["equity"].iloc[[0, -1]]
    if not np.allclose([net, gross - commission - spread - swap], end - start, atol=1e-8, rtol=1e-10):
        raise ValueError("Drawdown attribution does not reconcile with the equity change")

    # Count trades with a P&L bar in the window, including a position carried in.
    ids, _, active = trade_windows(window["position"])
    held = window["contract_units"].iloc[:-1].abs()  # exposure earning the next bar's P&L
    return {
        "start_equity": start, "end_equity": end,
        "gross_pnl": gross, "commission": commission, "spread": spread, "swap": swap, "net_pnl": net,
        "trades": int(ids.where(active).iloc[1:].nunique()),
        "exposure_percent": (held > 0).mean() * 100, "avg_units": held.mean(),
    }


def exposure_timing(window: pd.DataFrame, prices: pd.Series, config: BacktestConfig) -> dict:
    """Split a window's gross P&L into average exposure and timing, next to its costs.

        sum(q[t-1] * dP[t]) = mean(q) * sum(dP) + sum((q[t-1] - mean(q)) * dP[t])

    q is the executed position in ounces over every price interval, flat ones included. The
    window starts with its opening close, as in `attribute_window`. Timing describes this
    window: mean(q) and the price changes are only known at its end.
    """
    parts = attribute_window(window, config)
    oz = window["contract_units"].to_numpy()[:-1]
    moves = np.diff(prices.loc[window.index].to_numpy())
    mean_oz, change = oz.mean(), moves.sum()
    exposure, timing = mean_oz * change, ((oz - mean_oz) * moves).sum()
    # Gross comes from the engine's bookings, the split from positions and prices.
    if not np.isclose(exposure + timing, parts["gross_pnl"], atol=1e-6, rtol=1e-9):
        raise ValueError("Exposure and timing do not add up to the engine's gross P&L")
    return {**parts, "avg_units": mean_oz, "price_change": change, "exposure_pnl": exposure, "timing_pnl": timing}


def circular_timing(oz: np.ndarray, moves: np.ndarray) -> np.ndarray:
    """Timing P&L of every circular shift: element k = sum((oz[t-k] - mean(oz)) * moves[t]), k = 0 unshifted.

    One FFT cross-correlation gives all shifts. Rounding to 1e-6 USD removes its noise, so equal shifts tie.
    """
    spectrum = np.fft.rfft(moves) * np.conj(np.fft.rfft(oz - oz.mean()))
    return np.fft.irfft(spectrum, len(moves)).round(6)


def shifted_timing(
    oz: pd.DataFrame, moves: np.ndarray, blocks: np.ndarray, shifts: int | None, rng: np.random.Generator | None,
    *, bins: int = 0,
) -> dict[str, dict[str, dict]]:
    """Place each column's actual timing among circular shifts, per block and in total.

    oz holds the ounces carried into each price change, one column per run. Every replicate draws one
    offset per block from its full cycle, independently of the other blocks, and applies it to all
    columns. So columns are paired, and a column holding a difference gives the paired difference.
    A shift keeps each block's ounces, flat time included: gross P&L ranks exactly as timing does.
    shifts=None takes every offset once instead: the exact distribution, for a single block only.

    The percentile is the share of shifts strictly below the actual timing, the exceedance the rest.
    They describe this sample. They are not p-values (see reports/studies/v1_shifted_timing.md).
    """
    if shifts is None and len(set(blocks)) > 1:
        raise ValueError("shifts=None (every offset) needs a single block")
    actual, shifted = {}, {}
    for block in dict.fromkeys(blocks):
        rows = blocks == block
        offsets = np.arange(rows.sum()) if shifts is None else rng.integers(rows.sum(), size=shifts)
        cycles = {run: circular_timing(oz.loc[rows, run].to_numpy(), moves[rows]) for run in oz}
        actual[str(block)] = pd.Series({run: cycle[0] for run, cycle in cycles.items()})
        shifted[str(block)] = pd.DataFrame({run: cycle[offsets] for run, cycle in cycles.items()})
    actual["total"], shifted["total"] = sum(actual.values()), sum(shifted.values())

    result = {}
    for label, draws in shifted.items():
        exceedance = (draws >= actual[label]).mean()
        table = draws.quantile([0.5, 0.05, 0.95, 0.99]).set_axis(["median", "p5", "p95", "p99"]).T
        table = table.assign(actual=actual[label], percentile=100 * (1 - exceedance), exceedance=exceedance)
        result[label] = table.to_dict(orient="index")
        if bins and label == "total":
            for run, row in result[label].items():
                values = draws[run]
                lo, hi = min(values.min(), row["actual"]), max(values.max(), row["actual"])
                if lo < hi:
                    row["histogram"] = np.histogram(values, bins=bins, range=(lo, hi))
    return result


def shift_period(
    runs: dict[str, pd.DataFrame], prices: pd.Series, shifts: int, rng: np.random.Generator, *, bins: int = 0,
) -> dict:
    """Compare the runs' timing with circular shifts inside the period, each year and each quarter.

    The period is one block, so it takes every offset (exact). Years and quarters draw `shifts` random
    combinations of their own offsets.
    """
    index = runs["strategy"].index
    oz = pd.DataFrame({run: bt["contract_units"].to_numpy()[:-1] for run, bt in runs.items()})
    if "gated 1 oz" in runs:
        oz["gate increment"] = oz["gated 1 oz"] - oz["MA crossover"]
    moves = np.diff(prices.loc[index].to_numpy())
    ends = index[1:]  # a price change belongs to the block in which it ends
    years = ends.year.to_numpy()
    glob = shifted_timing(oz, moves, np.zeros(len(ends), int), None, None)
    annual = shifted_timing(oz, moves, years, shifts, rng, bins=bins)
    quarterly = shifted_timing(oz, moves, 10 * years + ends.quarter, shifts, rng)
    return {"global": {"total": glob["total"]}, "annual": annual, "quarterly": {"total": quarterly["total"]}}


# --- Exposure metrics ---


def exposure_from_position(
    bt: pd.DataFrame,
    *,
    pos_col: str = "position",
) -> float:
    """Percent of bars with non-zero exposure.

    Canonical definition (per your spec):
      Exposure% = mean(|position| > 0) * 100

    Notes
    -----
    - Computed on the native bar frequency of the backtest dataframe.
    - Position is treated as "in market" iff abs(position) > 0.
    """
    if bt is None or len(bt) == 0 or pos_col not in bt.columns:
        return float("nan")

    pos = bt[pos_col].fillna(0.0).astype(float)
    return float((pos.abs() > 0.0).mean() * 100.0)


@dataclass
class PeriodMetrics:
    """One independent run. Returns, exposure and drawdowns are in percent."""
    period: str
    capital: float
    equity: pd.Series
    ledger: pd.DataFrame
    pnl: float = np.nan
    benchmark: float = np.nan
    vs_bh: float = np.nan
    max_drawdown: float = np.nan
    sharpe: float = np.nan
    sharpe_ci_lo: float = np.nan
    sharpe_ci_hi: float = np.nan
    win_rate: float = np.nan
    avg_win: float = np.nan
    avg_loss: float = np.nan
    exposure: float = np.nan
    n_trades: int = 0
    benchmark_equity: pd.Series | None = None
    total_costs: float = 0.0


def period_metrics(
    periods: dict[str, pd.DataFrame], initial_capital: float | dict[str, float],
    baseline_periods: dict[str, pd.DataFrame] | None = None, *,
    equity_col: str = "equity", returns_col: str = "returns_net",
) -> list[PeriodMetrics]:
    """Shared full-resolution inputs and statistics for multi-year and annual runs."""
    rows = []
    for name, bt in periods.items():
        capital = float(initial_capital[name] if isinstance(initial_capital, dict) else initial_capital)
        if bt is None or bt.empty:
            rows.append(PeriodMetrics(name, capital, pd.Series(dtype=float), pd.DataFrame()))
            continue
        bt = bt.copy()
        bt.index = pd.to_datetime(bt.index, utc=True)
        bt = bt.sort_index()
        eq = bt[equity_col].astype(float)
        if capital <= 0:
            capital = float(eq.iloc[0])
        pnl = (eq.iloc[-1] / capital - 1) * 100
        bh = (baseline_periods or {}).get(name)
        benchmark = np.nan
        bh_eq = None
        if bh is not None and not bh.empty and equity_col in bh:
            bh_eq = bh[equity_col].astype(float)
            bh_eq.index = pd.to_datetime(bh_eq.index, utc=True)
            bh_eq = bh_eq.sort_index()
            benchmark = (float(bh_eq.iloc[-1]) / capital - 1) * 100
        ci = sharpe_bootstrap(eq)
        ledger = build_trade_ledger(bt, returns_col=returns_col, equity_col=equity_col)
        stats = trade_summary(ledger)
        rows.append(PeriodMetrics(
            name, capital, eq, ledger, pnl=pnl, benchmark=benchmark, vs_bh=pnl - benchmark,
            benchmark_equity=bh_eq,
            max_drawdown=max_drawdown_percent(eq), sharpe=sharpe(eq),
            sharpe_ci_lo=ci["lo"], sharpe_ci_hi=ci["hi"], exposure=exposure_from_position(bt),
            n_trades=stats["n_trades"], win_rate=100 * stats["win_rate"],
            avg_win=100 * stats["avg_win"], avg_loss=100 * stats["avg_loss"],
            total_costs=stats.get("sum_costs", 0.0),
        ))
    return rows


def feed_metrics(duka: pd.DataFrame, ic: pd.DataFrame, capital: float) -> dict | None:
    """Keep native runs for performance. Compare executed sizes on shared closes only."""
    shared = duka.index.intersection(ic.index)
    if len(shared) < 2:
        return None
    left, right = duka.loc[shared], ic.loc[shared]
    same = left.position == right.position
    active = (left.position != 0) | (right.position != 0)
    # Never turn a closure or a missing bar into a five-minute price change.
    consecutive = shared.to_series().diff() == pd.Timedelta(minutes=5)
    x, y = left.price.diff()[consecutive], right.price.diff()[consecutive]
    rows = period_metrics({"Dukascopy": duka, "IC Markets": ic}, capital)
    fields = ("pnl", "max_drawdown", "sharpe", "n_trades", "exposure", "total_costs")
    return {
        "rows": rows,
        "delta": {k: getattr(rows[1], k) - getattr(rows[0], k) for k in fields},
        "agreement": 100 * same.mean(), "active_agreement": 100 * same[active].mean(),
        "correlation": x.corr(y) if x.nunique() > 1 and y.nunique() > 1 else np.nan,
        "coverage": 100 * len(shared) / (len(duka) + len(ic) - len(shared)),
        "shared": len(shared), "duka_only": len(duka) - len(shared), "ic_only": len(ic) - len(shared),
    }


def daily_pnl(equity: pd.Series, capital: float) -> pd.Series:
    """UTC close-to-close dollars, including the first day relative to starting capital."""
    close = trading_day_closes(equity, tz="UTC", rollover_hour=0)
    return close - close.shift(fill_value=capital)


def daily_concentration(pnl: pd.Series, capital: float) -> dict:
    """Daily tails relative to initial capital and shares of gross winning/losing days."""
    wins, losses = pnl[pnl > 0], pnl[pnl < 0]
    return {
        "win_days": len(wins), "loss_days": len(losses),
        "ratio": len(wins) / len(losses) if len(losses) else np.nan,
        "p90_win": wins.quantile(.9) * 100 / capital,
        "p10_loss": losses.quantile(.1) * 100 / capital,
        "top5_share": 100 * wins.nlargest(5).sum() / wins.sum() if len(wins) else np.nan,
        "worst5_share": 100 * losses.nsmallest(5).sum() / losses.sum() if len(losses) else np.nan,
    }


def robustness_metrics(rows: list[PeriodMetrics], exclude: set[str]) -> dict:
    """Calendar contributions and concentration across independently reset years.

    Holdouts get their own rows only. Exclusions subtract observed contributions
    from the original observations without changing subsequent positions.
    """
    monthly, tails = {}, {}
    scored, daily = [], []
    for row in rows:
        days = daily_pnl(row.equity, row.capital)
        tails[row.period] = daily_concentration(days, row.capital)
        # Sum dollar changes before normalizing. A missing month stays missing.
        months = days.groupby(days.index.month).sum() * 100 / row.capital
        monthly[row.period] = months
        if row.period not in exclude and np.isfinite(row.pnl):
            scored.append(row)
            daily.append(days)

    years = pd.Series({r.period: r.pnl for r in scored}, dtype=float)
    profits = pd.Series([r.equity.iloc[-1] - r.capital for r in scored], dtype=float)
    net = profits.sum(min_count=1)
    months = pd.concat({r.period: monthly[r.period] for r in scored}) if scored else pd.Series(dtype=float)
    days = pd.concat(daily) if daily else pd.Series(dtype=float)
    top_days = days[days > 0].nlargest(5)
    trades = trade_concentration([r.ledger for r in scored])
    total = years.sum(min_count=1)
    return {
        "monthly": monthly, "daily": tails,
        "through": max((r.equity.index[-1] for r in rows if not r.equity.empty), default=None),
        "years": len(years), "profitable_years": int((years > 0).sum()),
        "median_year": years.median(), "worst_year": years.min(),
        "best_year": years.idxmax() if len(years) else None,
        "best_year_share": 100 * profits.max() / net if net > 0 else np.nan,
        "months": len(months), "profitable_months": int((months > 0).sum()),
        "best_month": months.idxmax() if len(months) else None,
        "sum_return": total, "without_best_year": total - years.max(),
        "without_best_month": total - months.max(),
        "net_pnl": net, "top_day_count": len(top_days),
        "pnl_without_best_days": net - top_days.sum(),
        "pnl_without_best_trades": net - trades["top_trade_pnl"],
        **trades,
    }
