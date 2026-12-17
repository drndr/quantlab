import numpy as np
import pandas as pd

from quantlab.engine.trades import extract_trade_log
from quantlab.strategies.buy_and_hold import BuyAndHoldStrategy
from quantlab.strategies.base import BacktestConfig


def test_buy_and_hold_makes_money_on_uptrend():
    # Simple deterministic uptrend
    idx = pd.date_range("2026-01-01", periods=50, freq="5min")
    prices = pd.Series(np.linspace(100.0, 110.0, len(idx)), index=idx)

    cfg = BacktestConfig(
        initial_capital=1000.0,
        leverage=1.0,  # unlevered baseline (matches runner semantics)
        lot_per_size=0.01,
        contract_size_per_lot=100.0,
        lag=0,
        fee_per_lot=0.0,
        spread_per_lot=0.0,
    )

    df = BuyAndHoldStrategy().run_backtest(prices, config=cfg).df

    # Should be profitable in a monotonic uptrend
    assert df["equity"].iloc[-1] > cfg.initial_capital

    # Exactly one trade segment for buy & hold (entry then stays in)
    trades = extract_trade_log(df)
    assert len(trades) == 1
    assert trades["trade_return"].iloc[0] > 0
