"""No gate looks ahead: a decision at a bar's close uses no data after it.

For every registered gate, positions computed on data cut off at bar T must equal the
positions computed on the full data, for every bar up to T. A gate that reads a later bar
(a shift(-1), a centred window, a backward fill, a whole-segment max) changes its last
bars when the data is cut, and fails here. T runs over every bar where the positions
change, plus regular cuts (see _cut_points).

What a run knows at bar T's close: the 5m bars stamped up to T, the 15m bars stamped up
to T (bars are stamped at their close), and the other symbols' prices up to T. The time
filter's allow mask comes from the calendar and market hours, known in advance, so it
is cut, not recomputed.

Every registered gate needs a case in CASES, so a new gate can't skip this test.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest

from quantlab.paths import DATA_ROOTS
from quantlab.strategies import TrendStrategyWithGates
from quantlab.strategies.gates import registered_gates

TREND = {"fast": 4, "slow": 12, "ma_kind": "ema"}  # crosses often: about 30 trades in five days

# One case per registered gate (several for gates with modes), with parameters that
# make it act often on the synthetic data below.
CASES: dict[str, list[dict]] = {
    "htf_confirm": [{"gate": "htf_confirm", "params": {"fast": 8, "slow": 24}}],
    "ema_sep": [{"gate": "ema_sep", "params": {"ema_fast": 20, "ema_slow": 80, "atr_n": 14, "sep_k": 0.1}}],
    "nochop": [{"gate": "nochop", "params": {"ema": 20, "lookback": 40, "min_closes": 25}}],
    "nochop_entry_held": [
        {"gate": "nochop", "params": {"ema": 20, "lookback": 40, "min_closes": 25, "entry_held": True}}
    ],
    "corr": [
        {
            "gate": "corr",
            "params": {"xag_window": 20, "xag_min_abs": 0.3, "xag_flip_lookback": 20, "xag_max_flips": 1,
                       "eur_window": 20, "eur_min_abs": 0.1, "eur_flip_lookback": 20, "eur_max_flips": 3},
        }
    ],
    "corr_and": [
        {
            "gate": "corr",
            "params": {"logic": "and", "xag_window": 20, "xag_min_abs": 0.3, "xag_flip_lookback": 20,
                       "xag_max_flips": 1, "eur_window": 20, "eur_min_abs": 0.1, "eur_flip_lookback": 20,
                       "eur_max_flips": 3},
        }
    ],
    "time_filter": [{"gate": "time_filter", "params": {}}],
    "ema_strength_sizing": [
        {"gate": "ema_strength_sizing", "params": {"ema_fast": 20, "ema_slow": 80, "atr_n": 14, "strong_k": 0.3}}
    ],
    "seasonality_cap": [{"gate": "seasonality_cap", "params": {"month_size_cap": {6: 0.5}}}],
    "churn": [{"gate": "churn", "params": {"min_on_bars": 3, "cooldown_bars": 6}}],
    "mid_loss_limiter": [{"gate": "mid_loss_limiter", "params": {"min_bars": 1, "max_bars": 48, "stop_ret": -0.0005}}],
    "no_recovery_exit": [{"gate": "no_recovery_exit", "params": {"bar_n": 6, "min_ret": 0.0}}],
    "profit_milestone": [{"gate": "profit_milestone", "params": {"bar_n": 3, "milestone_ret": 0.003}}],
    "rolling_max_exit": [
        {"gate": "rolling_max_exit", "params": {"window_bars": 6, "min_bars": 6, "min_peak_ret": 0.001}}
    ],
    "shock_exit": [{"gate": "shock_exit", "params": {"shock_exit_abs_ret": 0.003}}],
    "shock_exit_sigma_cooldown": [
        {"gate": "shock_exit", "params": {"shock_exit_sigma_k": 3.0, "shock_exit_sigma_window": 48,
                                          "shock_cooldown_bars": 6}}
    ],
    "fix_bounce": [
        {"gate": "fix_bounce", "params": {"start_hhmm": "12:00", "duration_minutes": 180, "min_vol_pct": 0.0}}
    ],
    "fix_bounce_vol": [
        {"gate": "fix_bounce", "params": {"start_hhmm": "12:00", "duration_minutes": 180, "vol_days": 2, "min_vol_pct": 1.0}}
    ],
    "clock_block": [
        {"gate": "clock_block", "params": {"start_hhmm": "08:00", "duration_minutes": 240, "tz": "Europe/London"}}
    ],
    "clock_block_suppress": [
        {
            "gate": "clock_block",
            "params": {"start_hhmm": "00:00", "duration_minutes": 720, "tz": "Europe/London", "mode": "suppress_entry"},
        }
    ],
    # Gates in combination, in the canonical order (current.yaml's v6 pipeline).
    "canonical": [
        {"gate": "ema_sep", "params": {"ema_fast": 20, "ema_slow": 80, "atr_n": 14, "sep_k": 0.05}},
        {"gate": "nochop", "params": {"ema": 20, "lookback": 40, "min_closes": 22}},
        {"gate": "time_filter", "params": {}},
        {"gate": "shock_exit", "params": {"shock_exit_abs_ret": 0.003}},
        {"gate": "clock_block", "params": {"start_hhmm": "08:00", "duration_minutes": 240, "tz": "Europe/London"}},
    ],
}

CUT_EVERY = 17  # regular cuts (prime, so they fall on every 15m phase)
FIRST_CUT = 50  # bars; earlier cuts leave the indicators almost no data


def _market() -> dict:
    """Five days of synthetic 5m XAUUSD (Wednesday to Tuesday, so a weekend in between; stamped
    at close) plus what the gates read."""
    rng = np.random.default_rng(7)
    idx = pd.date_range("2024-06-05 00:05", "2024-06-12 00:00", freq="5min", tz="UTC")
    idx = idx[(idx - pd.Timedelta(1, "ns")).dayofweek < 5]  # bars of Monday..Friday
    n = len(idx)
    drift = np.repeat(rng.choice([-4e-4, 0.0, 4e-4], size=n // 150 + 1), 150)[:n]  # trending stretches
    r = drift + rng.normal(0.0, 8e-4, n)
    shocks = rng.choice(n, size=12, replace=False)
    r[shocks] += rng.choice([-1.0, 1.0], size=12) * 0.006
    close = pd.Series(2300.0 * np.exp(np.cumsum(r)), index=idx)
    open_ = close.shift(1).fillna(close.iloc[0])
    wick = np.abs(rng.normal(0.0, 4e-4, n)) * close
    bars_5m = pd.DataFrame(
        {"open": open_, "high": np.maximum(open_, close) + wick, "low": np.minimum(open_, close) - wick, "close": close}
    )
    bars_15m = (
        bars_5m.resample("15min", label="right", closed="right")
        .agg({"open": "first", "high": "max", "low": "min", "close": "last"})
        .dropna()
    )
    xag = pd.Series(28.0 * np.exp(np.cumsum(0.8 * r + rng.normal(0.0, 6e-4, n))), index=idx)
    eur = pd.Series(1.08 * np.exp(np.cumsum(-0.2 * r + rng.normal(0.0, 4e-4, n))), index=idx).iloc[::2]  # sparser
    hour = idx.hour
    allow = pd.Series(~((hour >= 12) & (hour < 14)) & (idx.day != 11), index=idx)  # daily window + one full day
    return {"prices": close, "bars_15m": bars_15m, "prices_xag": xag, "prices_eur": eur, "allow_mask": allow}


MARKET = _market()


def _known_at(cut: pd.Timestamp) -> dict:
    """The market as known at `cut`'s close."""
    return {k: v.iloc[: v.index.searchsorted(cut, side="right")] for k, v in MARKET.items()}


def _positions(pipeline: list[dict], market: dict) -> pd.Series:
    cfg = {"trend": TREND, "pipeline": pipeline}
    strategy = TrendStrategyWithGates.from_config(cfg, allow_mask=market["allow_mask"])
    context = {k: v for k, v in market.items() if k != "prices"}
    return strategy.generate_positions(market["prices"], context=context)


def _cut_points(full: pd.Series, base: pd.Series) -> pd.DatetimeIndex:
    """Where to cut: every bar where the positions or the base signal change, plus regular cuts.

    A gate that peeks ahead acts early on full data: it changes the position at a bar where,
    cut there, it can't yet. Cutting at every change catches that even for rare events (a
    shock exit one bar early); the regular cuts catch peeks that change nothing on full data.
    """
    index = full.index
    changes = (full.ne(full.shift()) | base.ne(base.shift())).to_numpy()
    cuts = index[changes].union(index[::CUT_EVERY])
    return cuts[cuts >= index[FIRST_CUT]]


def test_every_registered_gate_has_a_case() -> None:
    covered = {spec["gate"] for pipeline in CASES.values() for spec in pipeline}
    missing = sorted(set(registered_gates()) - covered)
    assert not missing, f"add a truncation case to CASES for: {missing}"


@pytest.mark.parametrize("name", list(CASES))
def test_gate_uses_no_data_after_the_bar(name: str) -> None:
    pipeline = CASES[name]
    full = _positions(pipeline, MARKET)
    base = _positions([{"gate": "time_filter", "params": {"allow_mask": None}}], {**MARKET, "allow_mask": None})
    changed = int((full != base).sum())
    assert changed >= 10, f"{name}: the gate changes only {changed} bars here; the test would prove little"

    for cut in _cut_points(full, base):
        cut_run = _positions(pipeline, _known_at(cut))
        pd.testing.assert_series_equal(
            cut_run, full[full.index <= cut], check_names=False, check_freq=False,
            obj=f"{name}: positions with data cut at {cut} vs full data",
        )


@pytest.mark.skipif(not DATA_ROOTS["15m_ohlc"].exists(), reason="needs XAUUSD data (quantlab-download)")
def test_data_bars_are_stamped_at_their_close() -> None:
    # The gates join 15m values onto 5m bars by timestamp; that is only free of lookahead
    # if both are stamped at the close: the 15m bar stamped T closes with the 5m bar stamped T.
    from quantlab.data.loaders import load_dukascopy_ohlc

    day = dt.date(2024, 8, 1)
    b5 = load_dukascopy_ohlc(symbol="XAUUSD", start=day, end=day, root=DATA_ROOTS["5m_ohlc"])
    b15 = load_dukascopy_ohlc(symbol="XAUUSD", start=day, end=day, root=DATA_ROOTS["15m_ohlc"])
    both = b15.index.intersection(b5.index)
    assert len(both) > 50
    assert (b15.loc[both, "close"] == b5.loc[both, "close"]).all()
    first_5m = b5.index[b5.index > b15.index[0] - pd.Timedelta("15min")][0]
    assert b15["open"].iloc[0] == b5.loc[first_5m, "open"]  # and opens with the first 5m bar after the previous stamp
