"""The baselines (baselines.py) run through the pipeline with the config's warm-up and costs;
buy & hold is gold's price from the period's first close. Needs no market data."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from pydantic import ValidationError

import quantlab.rnd as rnd
from quantlab.baselines import BASELINES, baseline_strategy, run_baseline
from quantlab.configs.schema import Trend
from quantlab.engine.trades import extract_trade_log
from quantlab.pipeline import PreparedPeriod, backtest_config, data_spec
from quantlab.strategies import BuyAndHoldStrategy, MeanReversionStrategy, TrendStrategy, TrendStrategyWithGates

CFG = {"costs": {"fee_per_lot": 3.5, "spread_per_lot": 4.0}}
START = dt.date(2024, 1, 6)  # period start, after five days of warm-up


def _period(prices: pd.Series, name: str = "P") -> PreparedPeriod:
    load_start = prices.index[0].date()
    return PreparedPeriod(name=name, start=START, end=prices.index[-1].date(), prices=prices, context={}, load_start=load_start)


def _rising() -> pd.Series:
    """Ten days of 5m bars from 2024-01-01, rising every bar (warm-up: the first five days)."""
    idx = pd.date_range("2024-01-01", periods=12 * 24 * 10, freq="5min", tz="UTC")
    return pd.Series(np.linspace(2000.0, 2200.0, len(idx)), index=idx)


def _waves() -> pd.Series:
    idx = pd.date_range("2024-01-01", periods=12 * 24 * 10, freq="5min", tz="UTC")
    rng = np.random.default_rng(1)
    return pd.Series(2000.0 + np.cumsum(rng.normal(size=len(idx))), index=idx)


def test_buy_and_hold_is_golds_price_from_the_period_start() -> None:
    # A 1x margin check used to block the lagged entry for the entire rally.
    prices = _rising()
    df = run_baseline("buy_and_hold", CFG, prepared=[_period(prices)])["P"]

    traded = prices[prices.index >= pd.Timestamp(START, tz="UTC")]
    assert df.index[0] == traded.index[0]  # the warm-up bars are not traded
    held = df["contract_units"] != 0
    assert not held.iloc[0] and held.iloc[1:].all()  # lag=1: in from the second bar

    oz = 1000.0 / traded.iloc[0]  # ~100% of capital at the period's first close
    assert df["contract_units"].iloc[1] == pytest.approx(oz)
    assert df["costs"].sum() == 0.0
    assert df["equity"].iloc[-1] == pytest.approx(1000.0 + oz * (traded.iloc[-1] - traded.iloc[1]))
    trades = extract_trade_log(df)
    assert len(trades) == 1 and trades["trade_return"].iloc[0] > 0


@pytest.mark.parametrize("name", ["ma_crossover", "mean_reversion"])
def test_a_trading_baseline_is_its_strategy_with_warmup_and_the_config_costs(name: str) -> None:
    prices = _waves()
    df = run_baseline(name, CFG, prepared=[_period(prices)])["P"]

    direct = baseline_strategy(name).run_backtest(
        prices, config=backtest_config(CFG), evaluate_from=pd.Timestamp(START, tz="UTC")
    )
    pd.testing.assert_frame_equal(df, direct.df)
    assert df["costs"].sum() > 0.0
    assert set(df["contract_units"].round(9)) <= {0.0, 1.0}  # 1 oz


def test_ma_crossover_is_in_from_the_start_when_the_warmup_says_so() -> None:
    # Rising through the warm-up: EMA 30 is above EMA 110 before the period starts.
    df = run_baseline("ma_crossover", CFG, prepared=[_period(_rising())])["P"]
    assert (df["contract_units"].iloc[1:] == 1.0).all()


@pytest.mark.parametrize("kind", ["sma", "ema"])
def test_first_gate_receives_baseline_crossover_and_aligned_prices(kind: str) -> None:
    prices = _waves().iloc[::-1].copy()
    prices.iloc[10] = np.nan
    expected = TrendStrategy(30, 110, ma_kind=kind).generate_positions(prices)

    class DoubleSize:
        name = "double"

        def __call__(self, positions, px, context=None):
            pd.testing.assert_series_equal(px, prices.dropna().sort_index())
            pd.testing.assert_series_equal(positions, expected)
            return positions * 2

    gated = TrendStrategyWithGates(30, 110, ma_kind=kind, gates=[DoubleSize()])
    pd.testing.assert_series_equal(gated.generate_positions(prices), expected * 2)


def test_trend_strategies_keep_distinct_defaults_and_share_validation() -> None:
    assert TrendStrategy().name == "Trend(SMA 20/100)"
    assert TrendStrategyWithGates().name == "Trend(SMA 30/75) + []"
    for strategy in (TrendStrategy, TrendStrategyWithGates):
        with pytest.raises(ValueError, match="0 < fast < slow"):
            strategy(10, 10)


def test_trend_size_scales_the_position_after_the_gates() -> None:
    prices = _waves()
    pipeline = [{"gate": "shock_exit", "params": {"shock_exit_abs_ret": 0.0015}}]
    trend = {"fast": 30, "slow": 110, "ma_kind": "ema"}
    one = TrendStrategyWithGates.from_config({"trend": trend, "pipeline": pipeline}).generate_positions(prices)
    two = TrendStrategyWithGates.from_config({"trend": {**trend, "size": 2.0}, "pipeline": pipeline})
    assert (one == 0).any() and set(one) == {0.0, 1.0}
    pd.testing.assert_series_equal(two.generate_positions(prices), one * 2)
    assert two.name == "Trend(EMA 30/110, size 2) + [ShockExit(abs=0.0015)]"

    plain = TrendStrategy(30, 110, ma_kind="ema")
    pd.testing.assert_series_equal(TrendStrategy(30, 110, ma_kind="ema", size=2).generate_positions(prices),
                                   plain.generate_positions(prices) * 2)
    assert plain.name == "Trend(EMA 30/110)"
    for size in (0, 0.5, 1.5):  # 1 = 0.01 lot, the smallest position and the lot step
        with pytest.raises(ValueError, match="size must be a whole number of at least 1"):
            TrendStrategy(size=size)
    for size in (0, 0.5, 1.5, 2.5):  # the engine caps size at 2
        with pytest.raises(ValidationError) as err:
            Trend.model_validate({**trend, "size": size})
        assert [e["loc"] for e in err.value.errors()] == [("size",)]
    for size in (1, 2, 2.0):
        assert Trend.model_validate({**trend, "size": size}).size == size


def test_baselines_are_the_documented_strategies() -> None:
    assert set(BASELINES) == {"buy_and_hold", "ma_crossover", "mean_reversion"}
    ma = baseline_strategy("ma_crossover")
    assert isinstance(ma, TrendStrategy) and (ma.fast, ma.slow, ma.ma_kind) == (30, 110, "ema")
    mr = baseline_strategy("mean_reversion")
    assert isinstance(mr, MeanReversionStrategy) and (mr.lookback, mr.entry_z, mr.exit_z, mr.long_only) == (50, 1.0, 0.0, True)
    assert isinstance(baseline_strategy("buy_and_hold"), BuyAndHoldStrategy)
    with pytest.raises(ValueError, match="Unknown baseline"):
        baseline_strategy("momentum")


def test_mean_reversion_holds_until_the_mean_and_never_shorts() -> None:
    # Enter at 8 (z ≈ -1.34), hold at 9 (z ≈ -0.27), exit at the mean of [8, 9, 8.5].
    idx = pd.date_range("2024-01-01", periods=6, freq="5min")
    prices = pd.Series([10, 11, 8, 9, 8.5, 12], index=idx)
    pos = MeanReversionStrategy(lookback=3).generate_positions(prices)
    pd.testing.assert_series_equal(pos, pd.Series([0., 0., 1., 1., 0., 0.], index=idx))


def test_rnd_runs_a_baseline_on_the_configs_tuning_periods(monkeypatch, tmp_path: Path, capsys) -> None:
    loads: list[dict] = []

    def prepare(cfg: dict, periods: list | None = None, **kw: object) -> list[PreparedPeriod]:
        loads.append(kw)
        spec = data_spec(cfg, periods, strategy=kw.get("strategy"))
        return [_period(_rising(), name=n) for n, _, _ in spec.periods]

    monkeypatch.setattr(rnd, "prepare_periods", prepare)
    cfg = {
        **CFG,
        "periods": {
            "mode": "three_block",
            "score_exclude": ["C"],
            "three_block": {
                "p1": {"name": "A", "start": "2024-01-06", "end": "2024-01-10"},
                "p2": {"name": "B", "start": "2024-01-11", "end": "2024-01-15"},
                "p3": {"name": "C", "start": "2024-01-16", "end": "2024-01-20"},
            },
        },
        "trend": {"fast": 10, "slow": 30, "ma_kind": "ema"},
        # ema_sep reads 15m bars; a baseline doesn't need them
        "pipeline": [{"gate": "ema_sep", "params": {"ema_fast": 50, "ema_slow": 300, "atr_n": 20, "sep_k": 0.07}}],
    }
    path = tmp_path / "cfg.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    rnd.main(["run", "--config", str(path), "--baseline", "buy_and_hold"])

    out = json.loads(capsys.readouterr().out)
    assert out["baseline"] == "buy_and_hold"
    assert [p["period"] for p in out["periods"]] == ["A", "B", "TOTAL"]  # the holdout C is not run
    assert isinstance(loads[0]["strategy"], BuyAndHoldStrategy)
    assert not data_spec(cfg, strategy=loads[0]["strategy"]).need_htf
