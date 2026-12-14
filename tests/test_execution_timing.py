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


def test_flat_window_has_no_exposure_inside_it() -> None:
    # Uptrend across a month boundary with June blocked: no ounces held during any June bar.
    idx = pd.date_range("2024-05-31 20:00", "2024-06-01 02:00", freq="5min", tz="UTC")
    prices = pd.Series(2000.0 + np.arange(len(idx)) * 0.5, index=idx)
    cfg = {"time_filter": {"months": {"block": [6]}}, "pipeline": [{"gate": "time_filter", "params": {}}]}
    held = _held(_run(cfg, prices, dt.date(2024, 5, 31), dt.date(2024, 6, 1)))
    june = held.index.month == 6
    assert held[~june].iloc[-1] > 0  # held through the last May bar
    assert (held[june] == 0).all()  # and through no June bar
