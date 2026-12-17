"""Gross P&L = average exposure + timing, with hand-computed answers."""

import pandas as pd
import pytest

from quantlab.engine.backtest import backtest_positions_account_margin
from quantlab.engine.metrics import exposure_timing
from quantlab.rnd import timing_period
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
