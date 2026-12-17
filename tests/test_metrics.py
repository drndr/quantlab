import pandas as pd
import pytest

from quantlab.engine.metrics import (
    exposure_from_position, max_drawdown, max_drawdown_percent, period_metrics, robustness_metrics, sharpe,
)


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


def test_robustness_reconciles_months_and_excludes_holdouts_from_concentration():
    def run(year, balances):
        dates = pd.to_datetime([f"{year}-{day}" for day in ("01-01", "01-31", "03-01", "04-01")])
        equity = pd.Series([100, *balances], index=dates.insert(1, dates[0] + pd.Timedelta(minutes=5)))
        return pd.DataFrame({"equity": equity, "position": 1., "returns_net": equity.pct_change().fillna(0)})

    periods = {"2020": run(2020, [105, 110, 105, 105]), "2021": run(2021, [100, 115, 115, 115]),
               "holdout": run(2022, [100, 900, 900, 900])}
    rows = period_metrics(periods, 100)
    stats = robustness_metrics(rows, {"holdout"})
    assert stats["monthly"]["2020"].to_dict() == {1: 10, 3: -5, 4: 0}
    assert stats["daily"]["2020"]["win_days"] == 2  # Includes the first close.
    for row in rows:
        assert stats["monthly"][row.period].sum() == pytest.approx(row.pnl)
    assert (stats["profitable_months"], stats["months"]) == (2, 6)
    assert stats["best_year_share"] == 75
    assert stats["median_year"] == pytest.approx(10)
    assert stats["without_best_year"] == pytest.approx(5)
    assert stats["without_best_month"] == pytest.approx(5)
    assert stats["pnl_without_best_days"] == -5
    assert stats["pnl_without_best_trades"] == 0
    assert pd.isna(robustness_metrics(rows, set(periods))["best_year_share"])
