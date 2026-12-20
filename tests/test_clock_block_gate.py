"""Unit tests for ClockBlockGate: London GMT/BST DST, lag=1 flat window, suppress_entry, and shock_exit ordering."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest

from quantlab.pipeline import PreparedPeriod, run_config_periods
from quantlab.strategies import BacktestConfig, TrendStrategyWithGates
from quantlab.strategies.gates import ClockBlockGate


def test_clock_block_tracks_london_gmt_and_bst() -> None:
    # Winter (GMT = UTC): 10:20-10:25 London == 10:20-10:25 UTC.
    idx_winter = pd.date_range("2024-01-10 08:30", "2024-01-10 11:00", freq="5min", tz="UTC")
    # Summer (BST = UTC+1): 10:20-10:25 London == 09:20-09:25 UTC.
    idx_summer = pd.date_range("2024-07-10 08:30", "2024-07-10 11:00", freq="5min", tz="UTC")

    gate = ClockBlockGate(start_hhmm="10:20", duration_minutes=10, tz="Europe/London", mode="force_flat")
    for idx, expected_zero_utc in [
        (idx_winter, ["10:20", "10:25"]),
        (idx_summer, ["09:20", "09:25"]),
    ]:
        pos = pd.Series(1.0, index=idx)
        prices = pd.Series(2000.0, index=idx)
        out = gate(pos, prices)
        got = [ts.strftime("%H:%M") for ts in out.index[out == 0.0]]
        assert got == expected_zero_utc


def test_clock_block_executes_1025_to_1035_flat_under_engine_lag() -> None:
    # Steady uptrend so base crossover is long; clock_block exits at 10:25 close and re-enters at 10:35 close (GMT).
    idx = pd.date_range("2024-01-10 09:00", "2024-01-10 11:00", freq="5min", tz="UTC")
    prices = pd.Series(2000.0 + np.arange(len(idx)) * 0.5, index=idx)
    period = PreparedPeriod(name="P", start=dt.date(2024, 1, 10), end=dt.date(2024, 1, 10), prices=prices, context={})
    cfg = {
        "trend": {"fast": 3, "slow": 6, "ma_kind": "ema", "size": 2.0},
        "pipeline": [
            {"gate": "clock_block", "params": {"start_hhmm": "10:20", "duration_minutes": 10, "tz": "Europe/London"}}
        ],
    }
    bt = run_config_periods(cfg, prepared=[period], bt_config=BacktestConfig())["P"]
    held = bt["contract_units"].shift(1).fillna(0.0)
    # 0 oz held on bars closing 10:30 and 10:35 (i.e. flat from 10:25 close to 10:35 close), back to 2 oz at 10:40 close.
    window = held.loc["2024-01-10 10:20":"2024-01-10 10:45"]
    flat_closes = [ts.strftime("%H:%M") for ts in window.index[window == 0.0]]
    assert flat_closes == ["10:30", "10:35"]
    assert float(held.loc["2024-01-10 10:25"]) == 2.0
    assert float(held.loc["2024-01-10 10:40"]) == 2.0


def test_clock_block_suppress_entry_keeps_open_and_blocks_new() -> None:
    idx = pd.date_range("2024-01-10 10:10", "2024-01-10 10:40", freq="5min", tz="UTC")
    prices = pd.Series(2000.0, index=idx)
    gate = ClockBlockGate(start_hhmm="10:20", duration_minutes=10, tz="Europe/London", mode="suppress_entry")

    # Already open before 10:20 -> stays open through 10:20 and 10:25.
    pos_open = pd.Series(1.0, index=idx)
    assert (gate(pos_open, prices) == 1.0).all()

    # Flat before 10:20, tries to enter at 10:20 -> blocked at 10:20 and 10:25, enters at 10:30.
    pos_new = pd.Series([0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0], index=idx)
    out = gate(pos_new, prices)
    assert [ts.strftime("%H:%M") for ts in out.index[out > 0.0]] == ["10:30", "10:35", "10:40"]


def test_clock_block_after_shock_exit_does_not_resurrect_shocked_trade() -> None:
    idx = pd.date_range("2024-01-10 09:00", "2024-01-10 11:00", freq="5min", tz="UTC")
    prices = pd.Series(2000.0 + np.arange(len(idx)) * 0.5, index=idx)
    # Trigger a +1% shock at 10:00 (before the 10:20 clock block) while base trend remains long.
    prices.loc["2024-01-10 10:00":] *= 1.01
    cfg = {
        "trend": {"fast": 3, "slow": 6, "ma_kind": "ema", "size": 2.0},
        "pipeline": [
            {"gate": "shock_exit", "params": {"shock_exit_abs_ret": 0.007}},
            {"gate": "clock_block", "params": {"start_hhmm": "10:20", "duration_minutes": 10, "tz": "Europe/London"}},
        ],
    }
    pos = TrendStrategyWithGates.from_config(cfg).generate_positions(prices, context={})
    # Once shock_exit closes the trade at 10:00, it must stay flat after 10:25 as well.
    assert (pos.loc["2024-01-10 10:00":] == 0.0).all()


def test_clock_block_midnight_wrap_and_validation() -> None:
    idx = pd.date_range("2024-01-10 23:45", "2024-01-11 00:15", freq="5min", tz="UTC")
    gate = ClockBlockGate(start_hhmm="23:55", duration_minutes=10, tz="UTC")
    out = gate(pd.Series(1.0, index=idx), pd.Series(2000.0, index=idx))
    assert [ts.strftime("%H:%M") for ts in out.index[out == 0.0]] == ["23:55", "00:00"]

    with pytest.raises(ValueError):
        ClockBlockGate(duration_minutes=0)
    with pytest.raises(ValueError):
        ClockBlockGate(mode="invalid")
