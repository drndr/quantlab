"""Run one explorer entry (a baseline or a config) and write its reports."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .config import StrategyInfo, get_strategies, performance_periods
from ..baselines import baseline_strategy, run_baseline
from ..configs.schema import validate_config_dict
from ..engine.metrics import feed_metrics, shift_period, start_metrics
from ..paths import DATA
from ..periods import build_periods, holdout_names
from ..pipeline import backtest_config, cost_lines, data_spec, prepare_periods, run_config_periods
from .. import report_periods_equity_only, report_robustness
from ..reporting.generate_trades_report import report_periods_trades_html
from ..reporting.report_common import ALL_YEARS


def start_date_sensitivity(cfg: dict, baseline: str | None = None) -> dict:
    """Monthly restarts through the same last close. Only raw input bars are shared."""
    _, first, end = performance_periods(cfg)[0]
    year = pd.DateOffset(years=1)
    month_starts = pd.date_range(first, pd.Timestamp(end) + pd.Timedelta(days=1) - year, freq="MS")
    periods = [(d.strftime("%Y-%m"), d.date(), end) for d in month_starts]
    if not periods:
        return {"rows": []}

    strategy = baseline_strategy(baseline) if baseline else None
    prepared = prepare_periods(cfg, periods, strategy=strategy)
    config = backtest_config(cfg)
    last = prepared[0].prices.index[-1]
    # A midnight close belongs to the preceding file. Ignore an unfinished final month.
    until = (last - pd.Timedelta(1, "ns")).normalize() + pd.Timedelta(days=1)
    rows = []
    for p in prepared:
        if pd.Timestamp(p.start, tz="UTC") + year > until:
            break
        if baseline:
            frame = run_baseline(baseline, cfg, prepared=[p], bt_config=config)[p.name]
        else:
            frame = run_config_periods(cfg, prepared=[p], bt_config=config)[p.name]
        leverage = None if baseline == "buy_and_hold" else config.leverage
        bars_5m = p.context.get("bars_5m") if p.context else None
        lo = bars_5m["low"] if isinstance(bars_5m, pd.DataFrame) and "low" in bars_5m else None
        hi = bars_5m["high"] if isinstance(bars_5m, pd.DataFrame) and "high" in bars_5m else None
        rows.append({"start": p.name, **start_metrics(frame, p.prices, config.initial_capital, leverage, low=lo, high=hi)})
    return {"rows": rows, "through": last.isoformat(), "capital": config.initial_capital,
            "holdouts": bool(holdout_names(cfg)), "leveraged": baseline != "buy_and_hold"}


def position_shifts(cfg: dict, baseline: str | None = None) -> dict:
    """Run continuous blocks in CLI order, then holdouts so tuning offsets stay unchanged."""
    if baseline == "buy_and_hold":
        return {}
    strategy = baseline_strategy(baseline) if baseline else None
    periods = prepare_periods(cfg, build_periods(cfg), strategy=strategy)
    frames = run_config_periods(cfg, prepared=periods, strategy=strategy)
    rng = np.random.default_rng(42)
    return {
        p.name: shift_period({"strategy": frames[p.name]}, p.prices, 10_000, rng, bins=48)["annual"]["total"]["strategy"]
        for p in periods
    }


def feed_comparison(cfg: dict, baseline: str | None = None) -> dict | None:
    """Compare the latest holdout with the local demo archive, independently of scoring."""
    strategy = baseline_strategy(baseline) if baseline else None
    spec = data_spec(cfg, strategy=strategy)
    holdouts = [p for p in spec.periods if p[0] in holdout_names(cfg)]
    if not holdouts or spec.need_corr:
        return None
    name, first, last = max(holdouts, key=lambda p: p[1])
    server = "ICMarketsEU-Demo"
    roots = {f"root_{m}m_ohlc": DATA / f"icmarkets_{m}m_ohlc" / server for m in (5, 15)}

    def dates(root):
        return {dt.date.fromisoformat(p.stem) for p in (root / spec.symbol).glob("*/????-??-??.parquet")
                if str(first) <= p.stem <= str(last)}

    days = dates(roots["root_5m_ohlc"])
    if not days:
        return None
    days &= dates(spec.root_5m)
    if spec.need_htf:
        days &= dates(roots["root_15m_ohlc"]) & dates(spec.root_15m)
    if not days:
        return None
    # The first archived day may start mid-session. Warm up from the next UTC midnight.
    start = min(days) + dt.timedelta(days=1 + spec.warmup_days)
    if start > max(days):
        return None
    periods = [(name, start, max(days))]
    config = backtest_config(cfg)

    def run(feed):
        prepared = prepare_periods(feed, periods, strategy=strategy)
        if baseline:
            bt = run_baseline(baseline, feed, prepared=prepared, bt_config=config)
        else:
            bt = run_config_periods(feed, prepared=prepared, bt_config=config)
        return bt[name].assign(price=prepared[0].prices)

    stats = feed_metrics(run(cfg), run({**cfg, "roots": roots}), config.initial_capital)
    if stats:
        stats.update(period=name, server=server, warmup=spec.warmup_days)
    return stats


def run_backtest(
    strategy_id: str,
    *,
    variant: str | None = None,  # None | "robustness"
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

        # Run timing on the original blocks before switching to annual resets.
        shifts = feeds = starts = None
        if variant not in {None, "robustness"}:
            raise ValueError(f"Invalid variant: {variant!r}")
        if variant == "robustness":
            baseline = info.id if info.kind == "baseline" else None
            starts = start_date_sensitivity(cfg, baseline)
            shifts = position_shifts(cfg, baseline)
            feeds = feed_comparison(cfg, baseline)
            cfg = {**cfg, "periods": {**(cfg.get("periods") or {}), "mode": "yearly"}}

        periods = performance_periods(cfg) if variant is None else build_periods(cfg)

        # The config's costs (commission, spread, overnight swap) for every entry that
        # trades; buy & hold runs without costs (see baselines.buy_and_hold_config).
        config = backtest_config(cfg)

        # Both curves use the same price bars and warm-up. Load them only once.
        strategy = baseline_strategy(info.id) if info.kind == "baseline" else None
        prepared = prepare_periods(cfg, periods, strategy=strategy)
        if strategy is not None:
            results = run_baseline(info.id, cfg, prepared=prepared, bt_config=config)
        else:
            results = run_config_periods(cfg, prepared=prepared, bt_config=config)
        if info.id == "buy_and_hold":
            baseline_results = results
        else:
            baseline_results = run_baseline("buy_and_hold", cfg, prepared=prepared, bt_config=config)

        report_path = get_report_path(strategy_id, variant=variant, kind="equity")
        report_path.parent.mkdir(parents=True, exist_ok=True)

        if info.id == "buy_and_hold":
            costs = [("None", "gold's price", "no commission, spread or overnight swap")]
        else:
            costs = cost_lines(config)
        _generate_report(
            results, info, report_path, cfg=cfg, baseline_results=baseline_results, variant=variant, costs=costs,
            shifts=shifts, feeds=feeds, starts=starts,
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
                    score_exclude=[*holdout_names(cfg), ALL_YEARS],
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
    shifts: dict | None = None,
    feeds: dict | None = None,
    starts: dict | None = None,
) -> None:
    """Write the performance (or robustness) report."""
    report_fn = report_robustness if (variant == "robustness") else report_periods_equity_only
    report_fn(
        periods=results,
        baseline_periods=baseline_results or None,
        out_path=report_path,
        title=info.name,
        initial_capital={name: 1000.0 for name in results},
        score_exclude=holdout_names(cfg) + ([ALL_YEARS] if variant is None else []),
        symbol=cfg["symbol"],
        **({"save_preview": True, "costs": costs} if variant is None
           else {"shifts": shifts, "feeds": feeds, "starts": starts}),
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
