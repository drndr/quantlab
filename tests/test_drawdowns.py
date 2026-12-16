import pandas as pd
import pytest

from quantlab.engine.backtest import backtest_positions_account_margin
from quantlab.engine.metrics import drawdown_episodes, max_drawdown_percent
from quantlab.rnd import attribute_period
from quantlab.strategies.base import BacktestConfig


def test_episodes_rank_open_and_recovered_declines():
    idx = pd.date_range("2024-01-01", periods=9, freq="h")
    equity = pd.Series([100, 100, 90, 90, 100, 120, 110, 80, 95], index=idx)
    worst, earlier = drawdown_episodes(equity, 2)
    assert worst["drawdown_percent"] == max_drawdown_percent(equity)
    assert worst["recovery"] is None and worst["recovery_hours"] is None
    assert worst["decline_hours"] == 2 and worst["underwater_hours"] == 3
    assert (earlier["peak"], earlier["trough"], earlier["recovery"]) == (idx[1], idx[2], idx[4])
    assert earlier["recovery_hours"] == 2
    assert drawdown_episodes(equity.cummax(), 5) == []


def test_common_windows_charge_only_turnover_and_swap_after_peak():
    idx = pd.date_range("2024-01-01", periods=5, freq="5min")
    cfg = BacktestConfig(fee_per_lot=10, spread_per_lot=20)

    def run(sizes):
        return backtest_positions_account_margin(
            prices=pd.Series([100, 120, 115, 114, 125], index=idx),
            positions_size=pd.Series(sizes, index=idx), lag=0, use_numba=False,
            fee_per_lot=cfg.fee_per_lot, spread_per_lot=cfg.spread_per_lot,
            swap_per_unit=pd.Series([0, 0, 0, 0.25, 0], index=idx),
        )

    base = run([1, 1, 2, 0, 0])
    variant = run([0, 0, 0, 1, 0])
    runs = {"base": (base, cfg), "variant": (variant, cfg)}
    result = attribute_period(runs, 1)
    episode = result["base"][0]
    a = episode["attribution"]["base"]
    # Already long at peak. Add 1 oz, then exit 2 oz at the trough.
    assert (a["trades"], a["avg_units"], a["exposure_percent"]) == (1, 1.5, 100)
    assert (a["gross_pnl"], a["commission"], a["spread"], a["swap"]) == pytest.approx((-7, .3, .6, .5))
    assert a["net_pnl"] == pytest.approx(-8.4)
    assert episode["delta"]["net_pnl"] == pytest.approx(8.1)  # variant pays only its entry
    assert result["variant"][0]["attribution"]["base"]["net_pnl"] == pytest.approx(-3.1)
    with pytest.raises(ValueError, match="timestamps"):
        attribute_period({**runs, "variant": (variant.iloc[1:], cfg)}, 1)
