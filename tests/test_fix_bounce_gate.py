"""Unit tests for FixBounceGate: London GMT/BST DST, lag=1 execution window, and causal vol filter."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest

from quantlab.pipeline import PreparedPeriod, run_config_periods
from quantlab.strategies import BacktestConfig
from quantlab.strategies.gates import FixBounceGate


def test_fix_bounce_tracks_london_gmt_and_bst() -> None:
    # Winter (GMT = UTC): 15:00-15:20 London == 15:00-15:20 UTC.
    idx_winter = pd.date_range("2024-01-10 13:30", "2024-01-10 16:00", freq="5min", tz="UTC")
    # Summer (BST = UTC+1): 15:00-15:20 London == 14:00-14:20 UTC.
    idx_summer = pd.date_range("2024-07-10 13:30", "2024-07-10 16:00", freq="5min", tz="UTC")

    gate = FixBounceGate(start_hhmm="15:00", duration_minutes=25, tz="Europe/London", min_vol_pct=0.0, size=1.0)
    for idx, expected_utc in [
        (idx_winter, ["15:00", "15:05", "15:10", "15:15", "15:20"]),
        (idx_summer, ["14:00", "14:05", "14:10", "14:15", "14:20"]),
    ]:
        pos = pd.Series(0.0, index=idx)
        prices = pd.Series(2000.0, index=idx)
        out = gate(pos, prices)
        got = [ts.strftime("%H:%M") for ts in out.index[out > 0]]
        assert got == expected_utc


def test_fix_bounce_never_shrinks_existing_position() -> None:
    idx = pd.date_range("2024-01-10 14:50", "2024-01-10 15:35", freq="5min", tz="UTC")
    pos = pd.Series(2.0, index=idx)
    prices = pd.Series(2000.0, index=idx)
    gate = FixBounceGate(start_hhmm="15:00", duration_minutes=25, tz="Europe/London", min_vol_pct=0.0, size=1.0)
    out = gate(pos, prices)
    assert (out == 2.0).all()


def test_fix_bounce_executes_1505_to_1530_under_engine_lag() -> None:
    # Steady downtrend so base crossover is flat; fix_bounce opens at 15:05 close and exits at 15:30 close (GMT).
    idx = pd.date_range("2024-01-10 14:00", "2024-01-10 16:00", freq="5min", tz="UTC")
    prices = pd.Series(2000.0 - np.arange(len(idx)) * 0.5, index=idx)
    period = PreparedPeriod(name="P", start=dt.date(2024, 1, 10), end=dt.date(2024, 1, 10), prices=prices, context={})
    cfg = {
        "trend": {"fast": 3, "slow": 6, "ma_kind": "ema", "size": 2.0},
        "pipeline": [
            {"gate": "fix_bounce", "params": {"start_hhmm": "15:00", "duration_minutes": 25, "min_vol_pct": 0.0}}
        ],
    }
    bt = run_config_periods(cfg, prepared=[period], bt_config=BacktestConfig())["P"]
    held = bt["contract_units"].shift(1).fillna(0.0)
    # Exposure is earned on bars closing 15:10, 15:15, 15:20, 15:25, 15:30 (i.e. held from 15:05 close to 15:30 close).
    exposed_closes = [ts.strftime("%H:%M") for ts in held.index[held > 0]]
    assert exposed_closes == ["15:10", "15:15", "15:20", "15:25", "15:30"]
    assert (held[held > 0] == 2.0).all()


def test_fix_bounce_vol_filter_uses_only_prior_completed_ny_days() -> None:
    # 5 quiet days followed by a huge intraday spike on day 6 BEFORE 15:00 London:
    # day 6 must still see prior days' low vol (no intraday leakage); day 7 sees the spike.
    idx = pd.date_range("2024-01-01 00:05", "2024-01-10 20:00", freq="5min", tz="UTC")
    idx = idx[(idx - pd.Timedelta(1, "ns")).dayofweek < 5]
    px = pd.Series(2000.0, index=idx)
    # Tiny daily moves on Jan 1..5 -> annualized vol << 10%
    for day, delta in [("2024-01-02", 0.5), ("2024-01-03", -0.5), ("2024-01-04", 0.5), ("2024-01-05", -0.5)]:
        px.loc[day:] += delta
    # Huge +5% jump on Monday Jan 8 at 10:00 UTC (before 15:00 London)
    px.loc["2024-01-08 10:00":] *= 1.05

    gate = FixBounceGate(start_hhmm="15:00", duration_minutes=25, tz="Europe/London", vol_days=3, min_vol_pct=15.0)
    out = gate(pd.Series(0.0, index=idx), px)
    # Jan 8 15:00 must NOT activate (vol only sees completed days through Jan 5!)
    assert (out.loc["2024-01-08"] == 0.0).all()
    # Jan 9 15:00 MUST activate (now Jan 8's +5% daily close is completed!)
    assert (out.loc["2024-01-09"] > 0.0).sum() == 5
