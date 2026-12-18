"""Gross P&L = average exposure + timing, timing against circular shifts, and mirrored gold, with hand-computed
answers."""

import datetime as dt
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from quantlab.engine.backtest import backtest_positions_account_margin
from quantlab.engine.metrics import circular_timing, exposure_timing, shifted_timing
from quantlab.pipeline import PreparedPeriod
from quantlab.rnd import mirror_period, shift_period, timing_period
from quantlab.strategies.base import BacktestConfig

CFG = BacktestConfig(fee_per_lot=10, spread_per_lot=20)
IDX = pd.DatetimeIndex(
    ["2023-12-29 21:50", "2023-12-29 21:55", "2024-01-02 00:05", "2024-01-02 00:10", "2024-01-02 00:15"], tz="UTC"
)
PRICES = pd.Series([100.0, 101, 104, 110, 108], index=IDX)  # moves 1, 3, 6, -2


def _run(sizes: list[float], swap: float = 0.25) -> pd.DataFrame:
    return backtest_positions_account_margin(
        prices=PRICES, positions_size=pd.Series(sizes, index=IDX), lag=0, use_numba=False,
        fee_per_lot=CFG.fee_per_lot, spread_per_lot=CFG.spread_per_lot,
        swap_per_unit=pd.Series([0, 0, 0, swap, 0], index=IDX),
    )


def test_split_counts_flat_intervals_and_reconciles_with_net():
    # Held into the four moves: 0, 2, 2, 0 oz, so 1 oz on average.
    row = exposure_timing(_run([0, 2, 2, 0, 1]), PRICES, CFG)
    assert (row["avg_units"], row["price_change"]) == (1, 8)
    assert (row["exposure_pnl"], row["timing_pnl"], row["gross_pnl"]) == pytest.approx((8, 10, 18))
    assert (row["commission"], row["spread"], row["swap"], row["net_pnl"]) == pytest.approx((0.5, 1, 0.5, 16))


def test_constant_holding_has_no_timing():
    row = exposure_timing(_run([2, 2, 2, 2, 2]), PRICES, CFG)
    assert (row["exposure_pnl"], row["timing_pnl"]) == pytest.approx((16, 0))


def test_prices_must_match_the_run():
    with pytest.raises(ValueError, match="engine's gross"):
        exposure_timing(_run([0, 2, 2, 0, 1]), PRICES * 1.01, CFG)


def test_years_add_up_for_active_runs_but_passive_is_resized():
    result = timing_period({"strategy": _run([0, 2, 2, 0, 1])}, PRICES, CFG)
    total, y2023, y2024 = (result["windows"][k] for k in ("total", "2023", "2024"))
    # The move over New Year (+3) belongs to 2024, which holds 2, 2, 0 oz.
    assert (y2023["strategy"]["price_change"], y2024["strategy"]["price_change"]) == (1, 7)
    assert (y2024["strategy"]["exposure_pnl"], y2024["strategy"]["timing_pnl"]) == pytest.approx((28 / 3, 26 / 3))
    for key in ("gross_pnl", "commission", "spread", "swap", "net_pnl"):
        assert y2023["strategy"][key] + y2024["strategy"][key] == pytest.approx(total["strategy"][key])
    assert result["timing_between_years"]["strategy"] == pytest.approx(10 - 26 / 3)
    # Passive holds 1 oz over the period, but 0 and 4/3 oz in its years, so they do not add up.
    assert [w["passive"]["gross_pnl"] for w in (total, y2023, y2024)] == pytest.approx([8, 0, 28 / 3])
    for window in (total, y2023, y2024):
        assert window["passive"]["gross_pnl"] == pytest.approx(window["strategy"]["exposure_pnl"])
        assert window["passive"]["timing_pnl"] == pytest.approx(0)


def test_circular_timing_moves_positions_later():
    # 0, 2, 2, 0 oz on moves 1, 3, 6, -2. One bar later: 0, 0, 2, 2 oz earn 8, which is all exposure.
    assert circular_timing(np.array([0.0, 2, 2, 0]), np.array([1.0, 3, 6, -2])).tolist() == [10, 0, -10, 0]


@pytest.mark.parametrize("n", [50, 51])
def test_fft_matches_rolling_the_positions(n):
    rng = np.random.default_rng(0)
    oz, moves = rng.integers(0, 3, n).astype(float), rng.normal(size=n)
    rolled = [((np.roll(oz, k) - oz.mean()) * moves).sum() for k in range(n)]
    assert circular_timing(oz, moves) == pytest.approx(rolled, abs=1e-5)


def test_exact_shifts_take_every_offset_and_count_ties_as_exceedances():
    oz, moves = pd.DataFrame({"a": [0.0, 2, 2, 0]}), np.array([1.0, 3, 6, -2])
    row = shifted_timing(oz, moves, np.zeros(4, int), None, None)["total"]["a"]  # 10, 0, -10, 0
    assert (row["actual"], row["median"], row["percentile"], row["exceedance"]) == (10, 0, 75, 0.25)
    assert (row["p5"], row["p95"], row["p99"]) == pytest.approx((-8.5, 8.5, 9.7))
    with pytest.raises(ValueError, match="needs a single block"):
        shifted_timing(oz, moves, np.array([1, 1, 2, 2]), None, None)


def test_shifts_stay_inside_their_block():
    # Long all of block 1, flat all of block 2: no shift inside a block can change anything.
    oz, moves = pd.DataFrame({"a": [1.0, 1, 1, 0, 0, 0]}), np.array([1.0, 2, 3, -4, 5, -6])
    blocks = np.array([1, 1, 1, 2, 2, 2])
    rng = np.random.default_rng(0)
    assert {r["a"]["p99"] for r in shifted_timing(oz, moves, blocks, 20, rng).values()} == {0}
    assert shifted_timing(oz, moves, blocks * 0, 20, rng)["total"]["a"]["p99"] > 0


def test_runs_share_offsets_so_the_gate_increment_is_paired():
    runs = {"strategy": _run([0, 2, 2, 0, 1]), "gated 1 oz": _run([0, 1, 1, 0, 1]), "MA crossover": _run([1, 1, 0, 1, 1])}
    split = timing_period(runs, PRICES, CFG)["windows"]
    for seed in range(5):  # one replicate: its median is that replicate
        study = shift_period(runs, PRICES, 1, np.random.default_rng(seed))
        for rows in (*study["annual"].values(), study["quarterly"]["total"]):
            for key in ("actual", "median"):
                assert rows["gate increment"][key] == pytest.approx(rows["gated 1 oz"][key] - rows["MA crossover"][key], abs=1e-5)
        for run in runs:
            assert study["global"]["total"][run]["actual"] == pytest.approx(split["total"][run]["timing_pnl"], abs=1e-5)
            assert study["annual"]["2024"][run]["actual"] == pytest.approx(split["2024"][run]["timing_pnl"], abs=1e-5)


def test_mirror_reflects_warm_up_and_15m_bars_in_the_first_evaluation_close():
    # Two warm-up bars on 31 December; the period starts on 1 January at 100, so P0 = 100.
    idx = pd.DatetimeIndex(["2023-12-31 23:50", "2023-12-31 23:55", "2024-01-01 00:00", "2024-01-01 00:05"], tz="UTC")
    bars = pd.DataFrame({"open": [50.0, 125], "high": [200.0, 125], "low": [40.0, 80], "close": [125.0, 100],
                         "vol": [7, 8]}, index=idx[[0, 2]])
    period = PreparedPeriod(
        name="A", start=dt.date(2024, 1, 1), end=dt.date(2024, 1, 31), load_start=dt.date(2023, 12, 31),
        prices=pd.Series([50.0, 200, 100, 125], index=idx), context={"bars_15m": bars, "prices_xag": None},
    )
    mirrored = mirror_period(period)
    assert mirrored.prices.tolist() == [200, 50, 100, 80] and mirrored.prices.index.equals(idx)
    assert mirrored.context["bars_15m"].to_dict("list") == {
        "open": [200, 80], "high": [250, 125], "low": [50, 80], "close": [80, 100], "vol": [7, 8]
    }
    assert mirrored.context["bars_15m"].index.equals(bars.index) and period.prices.iloc[0] == 50  # copy, not in place
    with pytest.raises(ValueError, match="other assets"):
        mirror_period(replace(period, context={**period.context, "prices_xag": period.prices}))
