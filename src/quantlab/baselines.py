"""The three simple baselines the explorer runs next to the strategy.

    buy_and_hold    gold's price: about 100% of capital in gold for the whole period (bought at the
                    second bar's close, like any decision made on the first), no leverage, no costs
                    (see `buy_and_hold_config`)
    ma_crossover    long 1 oz while EMA 30 > EMA 110 on 5m closes: the base signal of
                    trend_based_gates_v1 without its gates, so it shows what the gates add
    mean_reversion  long 1 oz when the 5m close is one standard deviation below its 50-bar
                    mean (z <= -1), flat once it is back at the mean (z >= 0)

Each runs over a config's periods, with its warm-up and costs (buy & hold: no costs), through
pipeline.py (the same path as the strategy); the config's gates and time filter are not used.
"""

from __future__ import annotations

import dataclasses
from typing import Callable

import pandas as pd

from .periods import check_period_names
from .pipeline import Period, PreparedPeriod, backtest_config, prepare_periods, run_config_periods
from .strategies import (
    BacktestConfig,
    BuyAndHoldStrategy,
    MeanReversionStrategy,
    StrategyBase,
    TrendStrategy,
)

BASELINES: dict[str, tuple[str, Callable[[], StrategyBase]]] = {
    "buy_and_hold": ("Buy & hold", BuyAndHoldStrategy),
    "ma_crossover": ("MA crossover (EMA 30/110)", lambda: TrendStrategy(fast=30, slow=110, ma_kind="ema")),
    "mean_reversion": (
        "Mean reversion (z-score, 50 bars)",
        lambda: MeanReversionStrategy(lookback=50, entry_z=1.0, exit_z=0.0),
    ),
}


def baseline_strategy(name: str) -> StrategyBase:
    if name not in BASELINES:
        raise ValueError(f"Unknown baseline {name!r} (baselines: {sorted(BASELINES)})")
    return BASELINES[name][1]()


def buy_and_hold_config(prices: pd.Series, config: BacktestConfig) -> BacktestConfig:
    """Engine config for buy & hold: ~100% of capital in gold at `prices`' first close, unlevered, no costs.

    - No commission, spread or overnight swap: the baseline stands for gold's price
      (also as the "vs B&H" yardstick in the strategy reports).
    - lot_per_size makes position_size=1 worth ~initial_capital at the first close.
    - leverage=None turns off the margin check. The baseline is a yardstick, not an
      account. With a 1x check, any uptick before the (lagged) entry bar makes the
      position worth more than equity, so entry is skipped until price returns to the
      first close, or never, if it doesn't.
    """
    px0 = float(prices.iloc[0]) if len(prices) else 1.0
    lot_per_size = float(config.initial_capital) / max(1e-12, px0 * float(config.contract_size_per_lot))
    return dataclasses.replace(
        config,
        leverage=None,
        lot_per_size=lot_per_size,
        fee_per_lot=0.0,
        spread_per_lot=0.0,
        swap_long_over_fed_funds=None,
    )


def run_baseline(
    name: str,
    cfg: dict,
    periods: list[Period] | None = None,
    *,
    prepared: list[PreparedPeriod] | None = None,
    bt_config: BacktestConfig | None = None,
) -> dict[str, pd.DataFrame]:
    """Run baseline `name` over `cfg`'s periods (or `periods`) with its warm-up and costs.

    Returns {period name: backtest dataframe}, like `run_config_periods`.
    """
    strategy = baseline_strategy(name)
    if prepared is None:
        prepared = prepare_periods(cfg, periods, strategy=strategy)
    if bt_config is None:
        bt_config = backtest_config(cfg)
    if name != "buy_and_hold":
        return run_config_periods(cfg, prepared=prepared, bt_config=bt_config, strategy=strategy)

    # Buy & hold is sized on each period's first close (after the warm-up bars).
    check_period_names(p.name for p in prepared)
    out: dict[str, pd.DataFrame] = {}
    for p in prepared:
        traded = p.prices[p.prices.index >= pd.Timestamp(p.start, tz="UTC")]
        config = buy_and_hold_config(traded, bt_config)
        out.update(run_config_periods(cfg, prepared=[p], bt_config=config, strategy=strategy))
    return out
