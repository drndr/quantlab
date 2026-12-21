"""Run a strategy config over periods: one implementation for the webapp, rnd and tests.

    prepare_periods(cfg)          load each period's inputs once (only the data the gates read)
    run_config_periods(cfg, ...)  time filter -> strategy -> engine, for each period

Every caller (webui runner, rnd CLI and sweeps, regression tests, the baselines) goes
through these functions, so they all run exactly the same pipeline. A baseline passes its
own `strategy`; the config then supplies only the periods, warm-up and costs.
"""

from __future__ import annotations

import datetime as dt
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .data.loaders import load_dukascopy_ohlc
from .data.quality import check_alignment, check_bars, warn_on_gaps
from .paths import DATA_ROOTS, EVENT_CALENDAR, WORKSPACE
from .periods import build_periods, check_period_names
from .strategies import BacktestConfig, StrategyBase, TrendStrategyWithGates
from .time_filter import EventWindow, build_allow_mask_from_events, build_allow_mask_from_months, load_calendar_events

Period = tuple[str, dt.date, dt.date]

# The warm-up window may open on a weekend or market holiday, so its first bar can be
# a few days after the requested load start without any data being missing.
WARMUP_SLACK_DAYS = 3


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------


def load_period_data(
    symbol: str,
    start: dt.date,
    end: dt.date,
    *,
    need_htf: bool = False,
    need_corr: bool = False,
    corr_symbol: str = "XAGUSD",
    corr2_symbol: str = "EURUSD",
    root_5m: Path = DATA_ROOTS["5m_ohlc"],
    root_15m: Path = DATA_ROOTS["15m_ohlc"],
) -> dict[str, Any]:
    """Load all data needed for a period.

    Returns:
        dict with keys: prices, bars_5m, bars_15m (optional), prices_xag, prices_eur
    """
    def load_5m(ticker: str) -> pd.DataFrame:
        bars = load_dukascopy_ohlc(symbol=ticker, start=start, end=end, root=root_5m)
        check_bars(bars, ticker, 5, start, end)
        warn_on_gaps(bars.index, ticker, start, end)
        return bars

    bars_5m = load_5m(symbol)
    prices = bars_5m["close"].astype(float)

    data = {
        "prices": prices,
        "bars_5m": bars_5m,
    }

    if need_htf:
        bars_15m = load_dukascopy_ohlc(symbol=symbol, start=start, end=end, root=root_15m)
        check_bars(bars_15m, symbol, 15, start, end)
        check_alignment(bars_5m, bars_15m, symbol)
        data["bars_15m"] = bars_15m

    if need_corr:
        data["prices_xag"] = load_5m(corr_symbol)["close"].astype(float)
        data["prices_eur"] = load_5m(corr2_symbol)["close"].astype(float)

    return data


def data_needs(cfg: dict, strategy: StrategyBase | None = None) -> dict[str, bool]:
    """Which optional inputs the configured gate pipeline (or `strategy`, if given) reads.

    Derived from the strategy's own data_requirements, so data for gates that are not
    in the pipeline (e.g. XAGUSD/EURUSD for `corr`) is never loaded or required.
    Returns keyword arguments for `load_period_data`.
    """
    reqs = (strategy or TrendStrategyWithGates.from_config(cfg)).data_requirements
    return {"need_htf": "bars_15m" in reqs, "need_corr": "prices_xag" in reqs}


@dataclass(frozen=True)
class PreparedPeriod:
    """One period's inputs: main prices plus the context the gates read."""

    name: str
    start: dt.date
    end: dt.date
    prices: pd.Series
    context: dict[str, Any]
    load_start: dt.date | None = None  # earlier than `start` when warming up indicators


@dataclass(frozen=True)
class DataSpec:
    """Everything `prepare_periods` reads from a config: equal specs load the same data.

    Sweeps key their cache on it, so a candidate that changes the periods, warm-up,
    symbols or the gates' data needs gets its own data.
    """

    periods: tuple[Period, ...]
    warmup_days: int
    symbol: str
    need_htf: bool
    need_corr: bool
    corr_symbol: str
    corr2_symbol: str
    root_5m: Path
    root_15m: Path


def data_spec(
    cfg: dict,
    periods: list[Period] | None = None,
    *,
    warmup_days: int | None = None,
    strategy: StrategyBase | None = None,
) -> DataSpec:
    """The data a run of `cfg` (or of `strategy` on its periods) needs (defaults as in `prepare_periods`)."""
    if warmup_days is None:
        warmup_days = int((cfg.get("periods", {}) or {}).get("warmup_days", 0) or 0)
    roots = cfg.get("roots") or {}
    return DataSpec(
        periods=tuple(build_periods(cfg) if periods is None else periods),
        warmup_days=int(warmup_days),
        symbol=cfg.get("symbol", "XAUUSD"),
        **data_needs(cfg, strategy),
        corr_symbol=cfg.get("corr_symbol", "XAGUSD"),
        corr2_symbol=cfg.get("corr2_symbol", "EURUSD"),
        root_5m=(WORKSPACE / (roots.get("root_5m_ohlc") or DATA_ROOTS["5m_ohlc"])).resolve(),
        root_15m=(WORKSPACE / (roots.get("root_15m_ohlc") or DATA_ROOTS["15m_ohlc"])).resolve(),
    )


def prepare_periods(
    cfg: dict,
    periods: list[Period] | None = None,
    *,
    warmup_days: int | None = None,
    strategy: StrategyBase | None = None,
) -> list[PreparedPeriod]:
    """Load each period's inputs once (sweeps reuse them across candidates).

    `periods` defaults to the config's own periods (`build_periods(cfg)`).
    `warmup_days` defaults to the config's `periods.warmup_days` (0 = cold start).
    `strategy` (a baseline) replaces the config's gates in deciding which inputs to load.
    Reads the config only through `data_spec`.
    """
    spec = data_spec(cfg, periods, warmup_days=warmup_days, strategy=strategy)
    warmup_days, symbol = spec.warmup_days, spec.symbol

    out: list[PreparedPeriod] = []
    for name, start, end in spec.periods:
        load_start = start - dt.timedelta(days=warmup_days)
        if out and out[0].start <= start and end <= out[0].end:
            # Explorer loads the full history first. Reuse only raw bars, including
            # each block's own warm-up. Midnight closes belong to the previous file.
            lo = pd.Timestamp(load_start, tz="UTC")
            hi = pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)
            source = {"prices": out[0].prices, **out[0].context}
            data = {
                key: bars.iloc[bars.index.searchsorted(lo, "right"):bars.index.searchsorted(hi, "right")]
                for key, bars in source.items() if bars is not None
            }
        else:
            data = load_period_data(
                symbol,
                load_start,
                end,
                need_htf=spec.need_htf,
                need_corr=spec.need_corr,
                corr_symbol=spec.corr_symbol,
                corr2_symbol=spec.corr2_symbol,
                root_5m=spec.root_5m,
                root_15m=spec.root_15m,
            )
        if data["prices"].empty or data["prices"].index[-1] <= pd.Timestamp(start, tz="UTC"):
            raise ValueError(f"{name}: no {symbol} bars in evaluation period {start}..{end}")
        # Guard: the data may not reach back far enough (e.g. the dataset starts on the
        # first period's start). Run with whatever warm-up exists, and say so.
        first_day = data["prices"].index[0].date()
        if warmup_days and first_day > load_start + dt.timedelta(days=WARMUP_SLACK_DAYS):
            have = max(0, (start - first_day).days)
            warnings.warn(
                f"{name}: warm-up wants {warmup_days} days of {symbol} data from {load_start}, "
                f"but it starts {first_day}; running with {have} days of warm-up",
                stacklevel=2,
            )
            load_start = min(first_day, start)
        context = {
            "bars_5m": data.get("bars_5m"),
            "bars_15m": data.get("bars_15m"),
            "prices_xag": data.get("prices_xag"),
            "prices_eur": data.get("prices_eur"),
        }
        out.append(
            PreparedPeriod(name=name, start=start, end=end, prices=data["prices"], context=context, load_start=load_start)
        )
    return out


# ---------------------------------------------------------------------------
# Time filter
# ---------------------------------------------------------------------------


def time_filter_events(cfg: dict, start: dt.date, end: dt.date, calendar: Path = EVENT_CALENDAR) -> list[EventWindow]:
    """The windows of the config's `time_filter.events` in start..end.

    A calendar that is missing or doesn't cover start..end for a configured event
    raises (see load_calendar_events) instead of silently filtering nothing.
    """
    windows = {
        code: (float(w.get("pre_hours", 0.0)), float(w.get("post_hours", 0.0)))
        for code, w in ((cfg.get("time_filter") or {}).get("events") or {}).items()
    }
    return load_calendar_events(calendar, windows=windows, start=start, end=end) if windows else []


def load_time_filter_mask(
    index: pd.DatetimeIndex,
    start: dt.date,
    end: dt.date,
    *,
    cfg: dict,
    calendar: Path = EVENT_CALENDAR,
) -> pd.Series | None:
    """Allow-mask for the part of `time_filter` known in advance (False = blocked): months and scheduled events.

    None when the config has no time_filter (the time_filter gate is then a no-op).
    Unscheduled events depend on when the decision is made: see `decision_allow_mask`.
    """
    tf = cfg.get("time_filter") or {}
    if not tf:
        return None

    allow = build_allow_mask_from_months(index, block=(tf.get("months") or {}).get("block") or [])

    events = [e for e in time_filter_events(cfg, start, end, calendar) if e.scheduled]
    if events:
        allow = allow & build_allow_mask_from_events(index, events=events)

    return allow.astype(bool)


def decision_allow_mask(
    index: pd.DatetimeIndex,
    start: dt.date,
    end: dt.date,
    *,
    cfg: dict,
    lag: int,
    calendar: Path = EVENT_CALENDAR,
) -> pd.Series | None:
    """Which bars may decide to hold a position under the time filter (False = must be flat).

    A decision at bar t fills at bar t+lag's close and is held until bar t+lag+1 closes. It is
    allowed only if no blocked time falls inside that holding interval, measured in clock time:
    a weekend or holiday between the two bars counts, and after the last bar the market is
    assumed to continue. None when the config has no time_filter.

    An unscheduled event (an emergency rate cut) only blocks decisions made after it.

    The holding interval is read from the bars' own times, as if market hours were known in
    advance: true for weekends and holidays, not for an outage in the data.
    """
    if not (cfg.get("time_filter") or {}):
        return None
    if len(index) < 2:
        return load_time_filter_mask(index, start, end, cfg=cfg, calendar=calendar)

    t = pd.DatetimeIndex(index).as_unit("ns")  # whatever unit the data's timestamps are stored in
    step = pd.Timedelta(int(pd.Series(np.diff(t.asi8)).mode().iloc[0]), "ns")  # bar size
    closes = t.append(pd.DatetimeIndex(t[-1] + step * np.arange(1, lag + 2)))  # plus assumed bars after the data
    grid = pd.date_range(closes[0] - step, closes[-1], freq=step)  # clock time, closed hours included
    blocked = ~load_time_filter_mask(grid, start, end, cfg=cfg, calendar=calendar).to_numpy()
    blocked_upto = np.concatenate([[0], np.cumsum(blocked)])  # [i] = blocked grid bars among grid[:i]

    def count(t: pd.DatetimeIndex) -> np.ndarray:  # blocked grid bars closing at or before t
        return blocked_upto[grid.searchsorted(t, side="right")]

    n = len(t)
    held_from, held_to = closes[lag : lag + n], closes[lag + 1 : lag + 1 + n]
    allow = count(held_to) - count(held_from) == 0
    for e in time_filter_events(cfg, start, end, calendar):
        if not e.scheduled:
            allow &= ~((t > e.ts) & (held_from < e.ts + e.post))
    return pd.Series(allow, index=index)


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------


def backtest_config(cfg: dict) -> BacktestConfig:
    """Engine settings from a config (costs); everything else uses BacktestConfig defaults."""
    costs = cfg.get("costs", {}) or {}
    swap = costs.get("swap") or {}
    swap_on = bool(swap) and bool(swap.get("enabled", True))
    return BacktestConfig(
        fee_per_lot=float(costs.get("fee_per_lot", 0.0) or 0.0),
        spread_per_lot=float(costs.get("spread_per_lot", 0.0) or 0.0),
        swap_long_over_fed_funds=float(swap["long_over_fed_funds"]) if swap_on else None,
    )


def cost_lines(config: BacktestConfig) -> list[tuple[str, str, str]]:
    """What a run is charged, as (label, value, detail) rows for the webapp and the reports."""
    spread = 2 * config.spread_per_lot / float(config.contract_size_per_lot)
    swap = config.swap_long_over_fed_funds
    return [
        ("Commission", f"${2 * config.fee_per_lot:.2f} per lot", f"round turn (${config.fee_per_lot:.2f} per side)"),
        ("Spread", f"${spread:.2f}/oz", "fills at mid: half the spread per side, no extra slippage"),
        (
            ("Overnight swap", "off", "")
            if swap is None
            else ("Overnight swap", f"fed funds + {swap:.2f}%/yr", "on longs at 17:00 New York, Wednesday ×3")
        ),
    ]


def run_config_periods(
    cfg: dict,
    periods: list[Period] | None = None,
    *,
    prepared: list[PreparedPeriod] | None = None,
    bt_config: BacktestConfig | None = None,
    strategy: StrategyBase | None = None,
) -> dict[str, pd.DataFrame]:
    """Run `cfg` over each period and return {period name: backtest dataframe}.

    cfg:       config dict (callers validate it; see configs.schema)
    periods:   [(name, start, end)]; defaults to the config's own periods
    prepared:  inputs from `prepare_periods` to reuse (sweeps); loaded when omitted
    bt_config: engine settings; defaults to `backtest_config(cfg)`
    strategy:  run this instead of the config's trend + gates (the baselines, see
               baselines.py); the config then supplies only the periods, warm-up and
               costs, and there is no time filter
    """
    if prepared is None:
        prepared = prepare_periods(cfg, periods, strategy=strategy)
    check_period_names(p.name for p in prepared)
    if bt_config is None:
        bt_config = backtest_config(cfg)

    # Reused inputs (sweeps) were loaded for the base config. Fail loudly if this
    # config's gates need data that wasn't loaded (the gates would silently no-op).
    needs = data_needs(cfg, strategy)
    for p in prepared:
        missing = [
            k for k, need in (("bars_15m", needs["need_htf"]), ("prices_xag", needs["need_corr"]))
            if need and p.context.get(k) is None
        ]
        if missing:
            raise ValueError(f"{p.name}: config needs {missing}, which were not loaded for this run")

    out: dict[str, pd.DataFrame] = {}
    for p in prepared:
        load_start = p.load_start or p.start
        if strategy is None:
            mask = decision_allow_mask(pd.DatetimeIndex(p.prices.index), load_start, p.end, cfg=cfg, lag=bt_config.lag)
            run = TrendStrategyWithGates.from_config(cfg, allow_mask=mask)
        else:
            mask, run = None, strategy
        result = run.run_backtest(
            p.prices,
            context={**p.context, "allow_mask": mask},
            config=bt_config,
            # With warm-up, trade and measure only from the period start.
            evaluate_from=pd.Timestamp(p.start, tz="UTC") if load_start < p.start else None,
        )
        out[p.name] = result.df
    return out
