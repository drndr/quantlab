"""Base classes and protocols for trading strategies."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable, Any

import pandas as pd
import numpy as np

from ..engine.backtest import backtest_positions_account_margin
from ..engine.trades import extract_executions, extract_trade_log

@dataclass
class BacktestResult:
    """Result of a backtest run."""

    df: pd.DataFrame  # Full backtest dataframe (equity, pnl, positions, etc.)
    trades: list[dict] = field(default_factory=list)  # List of trade dicts (entry/exit pairs)

    # Metrics
    final_equity: float = 0.0
    total_return: float = 0.0
    sharpe: float = 0.0
    max_drawdown: float = 0.0
    trade_count: int = 0
    
    # Execution log (one row per position change)
    executions: pd.DataFrame | None = None

    def to_summary(self) -> dict:
        """Return a summary dict for reports."""
        return {
            "final_equity": self.final_equity,
            "total_return": self.total_return,
            "sharpe": self.sharpe,
            "max_drawdown": self.max_drawdown,
            "trade_count": self.trade_count,
        }

@dataclass
class BacktestConfig:
    """Configuration for backtest execution.

    Costs:
    - fee_per_lot + spread_per_lot: per lot per side (fills are at mid, so the spread
      cost is half the spread).
    - swap_long_over_fed_funds: overnight swap on long positions, % a year over the fed
      funds rate (engine/swap.py). None = no swap.

    IC Markets Raw Spread, XAUUSD (Nov 2026): fee 3.50 ($7 round turn), spread 4.00
    ($0.08 average spread x 100 oz / 2), swap 1.10 (long swap -$48.97 per lot per night).
    """

    initial_capital: float = 1000.0
    leverage: float | None = 20.0  # positive float (e.g. 20.0) or None for no margin constraints
    lot_per_size: float = 0.01
    contract_size_per_lot: float = 100.0
    lag: int = 1
    max_size: float = 2.0
    margin_policy: str = "skip_entry"
    record_executions: bool = False

    # Absolute costs per lot per side (recommended)
    fee_per_lot: float = 0.0       # $ per lot commission (per side)
    spread_per_lot: float = 0.0    # $ per lot spread cost (per side, since fills at mid)
    swap_long_over_fed_funds: float | None = None  # % a year over fed funds; None = no swap

    # (legacy bps costs removed)

@runtime_checkable
class Strategy(Protocol):
    """Protocol for trading strategies.

    A strategy generates position signals from price data and optionally
    runs a full backtest. Implementations can be:
    - Simple functions wrapped in a class
    - Complex composable strategies with gates/filters

    Two-level design:
    1. generate_positions() - pure signal generation, no engine params
    2. run_backtest() - default implementation using engine
    """

    @property
    def name(self) -> str:
        """Strategy name for reports and logging."""
        ...

    @property
    def data_requirements(self) -> dict[str, str]:
        """Declare what data this strategy needs beyond the main price series.

        Returns:
            Dict mapping requirement name to description.
            Example: {"bars_15m": "15-minute OHLC for HTF confirmation"}
        """
        ...

    def generate_positions(
        self,
        prices: pd.Series,
        *,
        context: dict | None = None,
    ) -> pd.Series:
        """Generate position sizes from prices.

        This is the core signal generation logic. It should be pure:
        - No backtest parameters (leverage, costs, etc.)
        - No execution logic
        - Just: prices -> position signal

        Args:
            prices: Main price series (typically 5m close).
            context: Optional additional data needed by the strategy:
                - "bars_15m": DataFrame with 15m OHLC
                - "prices_xag": Series for XAGUSD correlation
                - "prices_eur": Series for EURUSD correlation
                - etc.

        Returns:
            Position sizes aligned with prices index.
            Typically 0/1/2 for long-only, or -1/0/1 for long/short.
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
        """Run a full backtest.

        Default implementation uses backtest_positions_account_margin.
        Subclasses can override for custom behavior.

        Args:
            prices: Main price series.
            context: Additional data for signal generation.
            config: Backtest engine configuration.
            evaluate_from: If set, signals use all of `prices` (indicator warm-up) but
                trading and metrics start at this timestamp.

        Returns:
            BacktestResult with equity curve, trades, and metrics.
        """
        ...


class StrategyBase:
    """Base class for strategies with default backtest implementation.

    Provides a default run_backtest() that:
    - Calls generate_positions()
    - Runs backtest_positions_account_margin()
    - Computes metrics
    - Extracts trades

    Subclasses only need to implement:
    - name property
    - generate_positions()
    - data_requirements (if needed)
    - default_config (optional, for strategy-specific defaults)
    """

    # Override in subclasses for strategy-specific defaults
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
        if evaluate_from is not None:
            # Indicators were warmed up on the bars before `evaluate_from`;
            # trade and measure only from there.
            prices = prices[prices.index >= evaluate_from]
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
        )

        # Compute metrics (canonical helpers live in quantlab.engine.metrics)
        from ..engine.metrics import max_drawdown as _max_dd, sharpe as _sharpe

        equity = df["equity"].astype(float)
        returns = df["returns_net"].astype(float)

        final_equity = float(equity.iloc[-1])
        total_return = (final_equity / config.initial_capital - 1.0) * 100

        # Canonical Sharpe: computed on daily returns derived from equity.
        sharpe = float(_sharpe(equity))

        # Max drawdown as percent
        max_drawdown = float(_max_dd(equity)) * 100

        # Trade log (canonical, see engine.trades) and the trade count from it
        trade_log = extract_trade_log(df)
        trades = trade_log.to_dict(orient="records")
        trade_count = int(len(trade_log))
        
        # Extract executions if requested
        executions = None
        if config.record_executions:
            executions = extract_executions(df, prices, config)

        return BacktestResult(
            df=df,
            trades=trades,
            final_equity=final_equity,
            total_return=total_return,
            sharpe=sharpe,
            max_drawdown=max_drawdown,
            trade_count=trade_count,
            executions=executions,
        )
