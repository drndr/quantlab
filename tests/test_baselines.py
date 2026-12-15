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

import quantlab.rnd as rnd
from quantlab.baselines import BASELINES, baseline_strategy, run_baseline
from quantlab.pipeline import PreparedPeriod, backtest_config, data_spec
from quantlab.strategies import BuyAndHoldStrategy, MeanReversionStrategy, TrendStrategy

CFG = {"costs": {"fee_per_lot": 3.5, "spread_per_lot": 4.0}}
START = dt.date(2024, 1, 6)  # period start, after five days of warm-up


def _period(prices: pd.Series, name: str = "P") -> PreparedPeriod:
    load_start = prices.index[0].date()
    return PreparedPeriod(name=name, start=START, end=prices.index[-1].date(), prices=prices, context={}, load_start=load_start)


def _rising() -> pd.Series:
    """Ten days of 5m bars from 2024-01-01, rising every bar (warm-up: the first five days)."""
    idx = pd.date_range("2024-01-01", periods=12 * 24 * 10, freq="5min", tz="UTC")
    return pd.Series(np.linspace(2000.0, 2200.0, len(idx)), index=idx)


def _waves(n: int = 3000, seed: int = 1) -> pd.Series:
    idx = pd.date_range("2024-01-01", periods=n, freq="5min", tz="UTC")
    rng = np.random.default_rng(seed)
    return pd.Series(2000.0 + np.cumsum(rng.normal(0.0, 1.0, n)), index=idx)


def test_buy_and_hold_is_golds_price_from_the_period_start() -> None:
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


@pytest.mark.parametrize("name", ["ma_crossover", "mean_reversion"])
def test_a_trading_baseline_is_its_strategy_with_warmup_and_the_config_costs(name: str) -> None:
    prices = _waves(12 * 24 * 10)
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


def test_baselines_are_the_documented_strategies() -> None:
    assert list(BASELINES) == ["buy_and_hold", "ma_crossover", "mean_reversion"]
    ma = baseline_strategy("ma_crossover")
    assert isinstance(ma, TrendStrategy) and (ma.fast, ma.slow, ma.ma_kind) == (30, 110, "ema")
    mr = baseline_strategy("mean_reversion")
    assert isinstance(mr, MeanReversionStrategy) and (mr.lookback, mr.entry_z, mr.exit_z, mr.long_only) == (50, 1.0, 0.0, True)
    assert isinstance(baseline_strategy("buy_and_hold"), BuyAndHoldStrategy)
    with pytest.raises(ValueError, match="Unknown baseline"):
        baseline_strategy("momentum")


def _mean_reversion_reference(px: pd.Series, lookback: int, entry_z: float, exit_z: float) -> pd.Series:
    """The long-only rule written out bar by bar."""
    mu = px.rolling(lookback, min_periods=lookback).mean()
    sd = px.rolling(lookback, min_periods=lookback).std(ddof=0)
    z = (px - mu) / sd
    state, out = 0.0, []
    for zi in z:
        if not pd.isna(zi):
            if state == 0.0 and zi <= -entry_z:
                state = 1.0
            elif state == 1.0 and zi >= -exit_z:
                state = 0.0
        out.append(state)
    return pd.Series(out, index=px.index)


def test_mean_reversion_follows_its_rule() -> None:
    px = _waves()
    pos = MeanReversionStrategy(lookback=50, entry_z=1.0, exit_z=0.0).generate_positions(px)
    pd.testing.assert_series_equal(pos, _mean_reversion_reference(px, 50, 1.0, 0.0), check_names=False)
    assert 0 < pos.diff().abs().sum()  # it trades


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
