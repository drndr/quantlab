import pandas as pd

from quantlab.engine.metrics import exposure_from_position, max_drawdown, max_drawdown_percent, sharpe


def test_max_drawdown_uses_running_peak():
    e = pd.Series([100, 110, 100, 120, 90, 130])
    assert max_drawdown(e) == -0.25
    assert max_drawdown_percent(e) == -25.0


def test_sharpe_constant_is_nan():
    # Flat equity => 0 daily returns => std=0 => Sharpe is undefined (nan)
    idx = pd.date_range("2025-01-01", periods=10, freq="D", tz="UTC")
    eq = pd.Series([100.0] * 10, index=idx)
    assert pd.isna(sharpe(eq))


def test_exposure_from_position_simple():
    bt = pd.DataFrame({"position": [0.0, 1.0, 1.0, 0.0]})
    # 2/4 bars in position
    assert exposure_from_position(bt) == 50.0
