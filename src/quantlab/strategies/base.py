"""Base classes and protocols for trading strategies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import pandas as pd

from ..engine.backtest import backtest_positions_account_margin


@dataclass
class BacktestResult:
    """Bar-by-bar results used to compute metrics and trades."""

    df: pd.DataFrame


@dataclass
class BacktestConfig:
    """Execution settings. The research config supplies commission, spread and swap."""

    initial_capital: float = 1000.0
    leverage: float | None = 20.0  # positive float (e.g. 20.0) or None for no margin constraints
    lot_per_size: float = 0.01
    contract_size_per_lot: float = 100.0
    lag: int = 1
    max_size: float = 2.0
    margin_policy: str = "skip_entry"

    fee_per_lot: float = 0.0       # $ per lot commission (per side)
    spread_per_lot: float = 0.0    # $ per lot spread cost (per side, since fills at mid)
    swap_long_over_fed_funds: float | None = None  # % a year over fed funds; None = no swap


@runtime_checkable
class Strategy(Protocol):
    """Strategy interface for signal generation and backtesting."""

    @property
    def name(self) -> str:
        """Strategy name for reports and logging."""
        ...

    @property
    def data_requirements(self) -> dict[str, str]:
        """Map context keys to descriptions, e.g. bars_15m for 15-minute OHLC."""
        ...

    def generate_positions(
        self,
        prices: pd.Series,
        *,
        context: dict | None = None,
    ) -> pd.Series:
        """Return target sizes aligned to prices, using the declared context data.

        The engine handles execution timing, margin and costs.
        """
        ...

    def run_backtest(
        self,
        prices: pd.Series,
        *,
        context: dict | None = None,
        config: BacktestConfig | None = None,
        evaluate_from: pd.Timestamp | None = None,
    ) -> BacktestResult:
        """Run the strategy with optional indicator warm-up before evaluate_from.

        All prices inform signals. Trading and measurement start at evaluate_from.
        """
        ...


class StrategyBase:
    """Run a strategy with the shared account engine.

    Subclasses provide name and generate_positions. Override data_requirements
    for extra inputs and default_max_size for a different default position cap.
    """

    default_max_size: float = 2.0

    @property
    def name(self) -> str:
        raise NotImplementedError("Subclasses must implement 'name'")

    @property
    def data_requirements(self) -> dict[str, str]:
        return {}

    def generate_positions(
        self,
        prices: pd.Series,
        *,
        context: dict | None = None,
    ) -> pd.Series:
        raise NotImplementedError("Subclasses must implement 'generate_positions'")

    def run_backtest(
        self,
        prices: pd.Series,
        *,
        context: dict | None = None,
        config: BacktestConfig | None = None,
        evaluate_from: pd.Timestamp | None = None,
    ) -> BacktestResult:
        """Default backtest implementation using the unified engine."""
        if config is None:
            config = BacktestConfig(
                max_size=self.default_max_size,
            )

        # Generate positions
        positions = self.generate_positions(prices, context=context)
        bars_5m = context.get("bars_5m") if context else None
        low = bars_5m["low"] if isinstance(bars_5m, pd.DataFrame) and "low" in bars_5m else None
        high = bars_5m["high"] if isinstance(bars_5m, pd.DataFrame) and "high" in bars_5m else None
        if evaluate_from is not None:
            # Indicators were warmed up on the bars before `evaluate_from`;
            # trade and measure only from there.
            prices = prices[prices.index >= evaluate_from]
            if low is not None:
                low = low[low.index >= evaluate_from]
            if high is not None:
                high = high[high.index >= evaluate_from]
        swap = None
        if config.swap_long_over_fed_funds is not None:
            from ..engine.swap import load_fed_funds, long_swap_per_oz
            from ..paths import FED_FUNDS

            swap = long_swap_per_oz(
                prices.dropna(), over_fed_funds=config.swap_long_over_fed_funds, rates=load_fed_funds(FED_FUNDS)
            )
        # Run backtest engine
        df = backtest_positions_account_margin(
            prices=prices,
            positions_size=positions,
            initial_capital=config.initial_capital,
            leverage=config.leverage,
            lot_per_size=config.lot_per_size,
            contract_size_per_lot=config.contract_size_per_lot,
            fee_per_lot=config.fee_per_lot,
            spread_per_lot=config.spread_per_lot,
            lag=config.lag,
            max_size=config.max_size,
            margin_policy=config.margin_policy,
            swap_per_unit=swap,
            low=low,
            high=high,
        )

        return BacktestResult(df=df)
