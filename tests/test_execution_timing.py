"""Execution timing: a decision at a bar's close fills at the next bar's close, and gates add no delay."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from quantlab.pipeline import PreparedPeriod, run_config_periods
from quantlab.strategies import BacktestConfig

TREND = {"fast": 3, "slow": 6, "ma_kind": "ema"}
NO_COSTS = BacktestConfig()


def _run(cfg: dict, prices: pd.Series, start: dt.date, end: dt.date) -> pd.DataFrame:
    period = PreparedPeriod(name="P", start=start, end=end, prices=prices, context={})
    return run_config_periods({"trend": TREND, **cfg}, prepared=[period], bt_config=NO_COSTS)["P"]


def _held(bt: pd.DataFrame) -> pd.Series:
    """Ounces held during each bar (bars are stamped by close time)."""
    return bt["contract_units"].shift(1).fillna(0.0)


def test_shock_exit_fills_at_the_next_bar_after_the_shock() -> None:
    idx = pd.date_range("2024-03-05 00:05", periods=60, freq="5min", tz="UTC")
    prices = pd.Series(2000.0 + np.arange(60) * 0.5, index=idx)  # steady uptrend: long
    shock_bar = idx[40]
    prices[shock_bar:] += 20.0  # +1% on one bar
    bt = _run({"pipeline": [{"gate": "shock_exit", "params": {"shock_exit_abs_ret": 0.007}}]}, prices, idx[0].date(), idx[-1].date())
    units = bt["contract_units"]
    assert units[idx[39]] > 0 and units[shock_bar] > 0  # still held at the shock bar's close
    assert (units[idx[41]:] == 0).all()  # exit fills at the next bar's close, and stays flat


JUNE_BLOCKED = {"time_filter": {"months": {"block": [6]}}, "pipeline": [{"gate": "time_filter", "params": {}}]}


def _in_june(index: pd.DatetimeIndex) -> np.ndarray:
    """Bars whose span lies in June (bars are stamped at their close)."""
    return (index - pd.Timedelta(1, "ns")).month == 6


def _uptrend(*pieces: pd.DatetimeIndex) -> pd.Series:
    idx = pieces[0].append(list(pieces[1:])) if len(pieces) > 1 else pieces[0]
    return pd.Series(2000.0 + np.arange(len(idx)) * 0.5, index=idx)


def test_flat_window_has_no_exposure_inside_it() -> None:
    # Uptrend across a month boundary with June blocked: no ounces held during any June bar.
    prices = _uptrend(pd.date_range("2024-05-31 20:00", "2024-06-01 02:00", freq="5min", tz="UTC"))
    held = _held(_run(JUNE_BLOCKED, prices, dt.date(2024, 5, 31), dt.date(2024, 6, 1)))
    june = _in_june(held.index)
    assert held[~june].iloc[-1] > 0  # held through the last May bar
    assert (held[june] == 0).all()  # and through no June bar


def test_no_position_carried_over_a_weekend_into_a_blocked_month() -> None:
    # June blocked, uptrend into July over a weekend (as on 30 June 2023): no entry at Friday's
    # last June bar, so nothing is held over the weekend gap; trading resumes in July.
    prices = _uptrend(
        pd.date_range("2023-06-29 18:00", "2023-06-30 21:00", freq="5min", tz="UTC"),
        pd.date_range("2023-07-02 22:05", "2023-07-03 02:00", freq="5min", tz="UTC"),
    )
    bt = _run(JUNE_BLOCKED, prices, dt.date(2023, 6, 29), dt.date(2023, 7, 3))
    assert bt["contract_units"][pd.Timestamp("2023-06-30 21:00", tz="UTC")] == 0
    assert _held(bt)[pd.Timestamp("2023-07-02 22:05", tz="UTC")] == 0  # the weekend gap
    assert _held(bt).iloc[-1] > 0  # long again in July


def test_data_ending_inside_a_blocked_month_opens_no_trade() -> None:
    # The backtest's data ends in June: no entry (and no commission) on its last bars.
    prices = _uptrend(pd.date_range("2024-05-31 20:00", "2024-06-01 00:55", freq="5min", tz="UTC"))
    bt = _run(JUNE_BLOCKED, prices, dt.date(2024, 5, 31), dt.date(2024, 6, 1))
    in_june = _in_june(bt.index)
    assert (bt["contract_units"][in_june] == 0).all() and bt["costs"][in_june].sum() == 0
