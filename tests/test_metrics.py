import pandas as pd
import pytest

from quantlab.engine.metrics import (
    daily_returns_from_equity, exposure_from_position, feed_metrics, max_drawdown, max_drawdown_percent, period_metrics,
    robustness_metrics, sharpe, start_metrics,
)


def test_max_drawdown_uses_running_peak():
    e = pd.Series([100, 110, 100, 120, 90, 130])
    assert max_drawdown(e) == -0.25
    assert max_drawdown_percent(e) == -25.0


def test_start_metrics_distinguish_drawdowns_and_check_margin_before_exit():
    index = pd.date_range("2022-01-01", periods=5, tz="UTC")
    prices = pd.Series(2000., index=index)
    frame = pd.DataFrame({"equity": [1000, 100, 3000, 1800, 3200],
                          "contract_units": [2, 0, 0, 0, 0]}, index=index)
    result = start_metrics(frame, prices, 1000, 20)
    assert result["dd"] == pytest.approx(-90)
    assert result["dollars"] == -1200
    assert result["pnl"] == 2200 and result["minimum"] == 100
    assert not result["survived"]  # Exactly 50% margin at the first exit.
    assert start_metrics(frame, prices, 1000, None)["survived"]
    frame["equity"] = 1000
    assert start_metrics(frame, prices, 1000, 20)["sharpe"] is None


def test_start_metrics_catches_intrabar_stop_out_when_closes_recover():
    index = pd.date_range("2022-01-01", periods=4, freq="5min", tz="UTC")
    prices = pd.Series([2000.0, 2000.0, 1980.0, 2000.0], index=index)
    low = pd.Series([2000.0, 2000.0, 1550.0, 1980.0], index=index)  # bar 2 wick -> equity $100, margin $200 (50%)
    frame = pd.DataFrame({"equity": [1000.0, 1000.0, 960.0, 1000.0],
                          "contract_units": [2.0, 2.0, 2.0, 0.0]}, index=index)
    close_only = start_metrics(frame, prices, 1000.0, 20.0)
    assert close_only["survived"] and close_only["minimum"] == 960.0
    intrabar = start_metrics(frame, prices, 1000.0, 20.0, low=low, high=prices)
    assert not intrabar["survived"] and intrabar["minimum"] == 100.0


def test_sharpe_constant_is_nan():
    # Flat equity => 0 daily returns => std=0 => Sharpe is undefined (nan)
    idx = pd.date_range("2025-01-01", periods=10, freq="D", tz="UTC")
    eq = pd.Series([100.0] * 10, index=idx)
    assert pd.isna(sharpe(eq))


def test_daily_returns_group_by_ny_1700_trading_days():
    # Winter (EST = UTC-5): 17:00 NY is 22:00 UTC.
    # Sunday reopen (23:05 UTC = 18:05 EST) merges into Monday; Monday 22:00 UTC closes Monday;
    # Monday 23:05 UTC opens Tuesday; Tuesday 22:00 UTC closes Tuesday.
    idx = pd.DatetimeIndex([
        "2024-01-07 23:05:00+00:00",  # Sun 18:05 EST -> Mon trading day
        "2024-01-08 22:00:00+00:00",  # Mon 17:00 EST -> Mon close (100 -> 110)
        "2024-01-08 23:05:00+00:00",  # Mon 18:05 EST -> Tue trading day
        "2024-01-09 22:00:00+00:00",  # Tue 17:00 EST -> Tue close (110 -> 121)
    ])
    eq = pd.Series([100.0, 110.0, 115.0, 121.0], index=idx)
    r = daily_returns_from_equity(eq)
    assert list(r.index) == [pd.Timestamp("2024-01-09")]
    assert r.iloc[0] == pytest.approx(0.10)


def test_daily_returns_follow_ny_dst():
    # Summer (EDT = UTC-4): 17:00 NY is 21:00 UTC.
    idx = pd.DatetimeIndex([
        "2024-07-08 21:00:00+00:00",  # Mon 17:00 EDT -> Mon close
        "2024-07-08 21:05:00+00:00",  # Mon 17:05 EDT -> Tue trading day
        "2024-07-09 21:00:00+00:00",  # Tue 17:00 EDT -> Tue close
    ])
    eq = pd.Series([100.0, 102.0, 105.0], index=idx)
    r = daily_returns_from_equity(eq)
    assert list(r.index) == [pd.Timestamp("2024-07-09")]
    assert r.iloc[0] == pytest.approx(0.05)


def test_exposure_from_position_simple():
    bt = pd.DataFrame({"position": [0.0, 1.0, 1.0, 0.0]})
    # 2/4 bars in position
    assert exposure_from_position(bt) == 50.0


def test_feed_comparison_keeps_native_runs_and_skips_gaps():
    idx = pd.date_range("2026-05-01", periods=5, freq="5min", tz="UTC")
    duka = pd.DataFrame({
        "price": [100, 101, 103, 105, 120], "position": [0, 1, 2, 1, 0],
        "equity": [100, 99, 101, 95, 110], "returns_net": 0., "costs": [0, 1, 0, 1, 0],
        "swap": [0, 0, 0, 1, 0],
    }, index=idx)
    ic = duka.drop(idx[3]).assign(price=[100, 102, 106, 90], position=[0, 1, 1, 1])
    ic.index = ic.index.as_unit("ms")
    result = feed_metrics(duka, ic, 100)
    assert result["coverage"] == 80 and result["duka_only"] == 1
    assert result["agreement"] == 50 and result["active_agreement"] == pytest.approx(100 / 3)
    assert result["correlation"] == pytest.approx(1)  # Only the two consecutive changes.
    assert result["rows"][0].equity.min() == 95
    assert result["delta"]["total_costs"] == -2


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
