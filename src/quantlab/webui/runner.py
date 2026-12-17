"""Run one explorer entry (a baseline or a config) and write its reports."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from .config import StrategyInfo, get_strategies
from ..baselines import run_baseline
from ..configs.schema import validate_config_dict
from ..periods import build_periods, holdout_names
from ..pipeline import backtest_config, cost_lines, run_config_periods
from .. import report_periods_equity_only, report_robustness
from ..reporting.generate_trades_report import report_periods_trades_html


def run_backtest(
    strategy_id: str,
    *,
    variant: str | None = None,  # None | "robustness"
    record_executions: bool = False,
) -> tuple[bool, str, Path]:
    """Run an entry of `get_strategies()` over its config's periods and write its reports.

    Returns:
        (success, output, report_path)
    """
    strategies = get_strategies()
    if strategy_id not in strategies:
        return False, f"Unknown strategy: {strategy_id}", Path(".")

    info = strategies[strategy_id]

    try:
        # A config entry runs its own file; a baseline takes the periods and costs from current.yaml.
        cfg = validate_config_dict(yaml.safe_load(info.config_path.read_text(encoding="utf-8")) or {})

        # Robustness: the same run, one period per year.
        if variant not in {None, "robustness"}:
            raise ValueError(f"Invalid variant: {variant!r}")
        if variant == "robustness":
            cfg = {**cfg, "periods": {**(cfg.get("periods") or {}), "mode": "yearly"}}

        periods = build_periods(cfg)

        # The config's costs (commission, spread, overnight swap) for every entry that
        # trades; buy & hold runs without costs (see baselines.buy_and_hold_config).
        config = backtest_config(cfg, record_executions=bool(record_executions))

        if info.kind == "baseline":
            results = run_baseline(info.id, cfg, periods, bt_config=config)
        else:
            results = run_config_periods(cfg, periods, bt_config=config)
        baseline_results = None
        if variant == "robustness" and info.id == "buy_and_hold":
            baseline_results = results
        elif variant == "robustness" or info.kind != "baseline":
            baseline_results = run_baseline("buy_and_hold", cfg, periods, bt_config=config)

        report_path = get_report_path(strategy_id, variant=variant, kind="equity")
        report_path.parent.mkdir(parents=True, exist_ok=True)

        if info.id == "buy_and_hold":
            costs = [("None", "gold's price", "no commission, spread or overnight swap")]
        else:
            costs = cost_lines(config)
        _generate_report(
            results, info, report_path, cfg=cfg, baseline_results=baseline_results, variant=variant, costs=costs
        )

        # Only the performance run also writes the trade breakdown.
        trades_line = ""
        if variant is None:
            trades_path = get_report_path(strategy_id, variant=None, kind="trades")
            try:
                report_periods_trades_html(
                    periods=results,
                    out_path=trades_path,
                    title=info.name,
                    symbol=cfg["symbol"],
                    score_exclude=holdout_names(cfg),
                    costs=costs,
                )
                trades_line = f"\nGenerated: {trades_path}"
            except Exception as e:
                # The performance report stands, but don't leave the previous run's trades next to it.
                trades_path.unlink(missing_ok=True)
                trades_line = f"\nTrade breakdown FAILED (no report written): {type(e).__name__}: {e}"

        return True, f"Generated: {report_path}{trades_line}", report_path

    except Exception as e:
        import traceback
        return False, f"Error: {e}\n{traceback.format_exc()}", Path(".")


def _generate_report(
    results: dict[str, pd.DataFrame],
    info: StrategyInfo,
    report_path: Path,
    *,
    cfg: dict,
    baseline_results: dict[str, pd.DataFrame] | None = None,
    variant: str | None = None,
    costs: list[tuple[str, str, str]] | None = None,
) -> None:
    """Write the performance (or robustness) report."""
    report_fn = report_robustness if (variant == "robustness") else report_periods_equity_only
    report_fn(
        periods=results,
        baseline_periods=baseline_results or None,
        out_path=report_path,
        title=info.name,
        initial_capital={name: 1000.0 for name in results},
        score_exclude=holdout_names(cfg),
        costs=costs,
        symbol=cfg["symbol"],
        **({"save_preview": True} if variant is None else {}),
    )


def get_report_path(strategy_id: str, *, variant: str | None = None, kind: str = "equity") -> Path | None:
    """Where an entry's report goes (None for an unknown entry or report).

    kind:     "equity" (the performance report) or "trades" (trade breakdown)
    variant:  None, or "robustness" (equity only; suffix "_robustness")
    """
    strategies = get_strategies()
    if strategy_id not in strategies:
        return None

    base = strategies[strategy_id].report
    trades = kind.strip().lower() in {"trades", "trade", "trade_breakdown"}

    if variant == "robustness":
        return None if trades else base.with_name(base.stem + "_robustness" + base.suffix)
    if variant is not None:
        return None
    return base.with_name(base.stem + "_trades" + base.suffix) if trades else base


def report_exists(strategy_id: str, *, variant: str | None = None, kind: str = "equity") -> bool:
    """Check if a report already exists."""
    path = get_report_path(strategy_id, variant=variant, kind=kind)
    return path is not None and path.exists()


def report_mtime(strategy_id: str, *, variant: str | None = None, kind: str = "equity") -> float | None:
    """Return report modification time (unix seconds) or None."""
    path = get_report_path(strategy_id, variant=variant, kind=kind)
    if path is None or not path.exists():
        return None
    try:
        return path.stat().st_mtime
    except Exception:
        return None
