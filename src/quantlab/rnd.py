"""quantlab-rnd: score, compare drawdowns, split out timing or sweep strategy configs on the tuning periods.

Output is JSON by default (strict: no NaN) with the details a result depends on: commit,
config fingerprint, price data fingerprint and last bar, calendar and rates fingerprint.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import random
import subprocess
import sys
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, replace
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from . import neighbourhood
from .engine.metrics import (
    attribute_window,
    drawdown_episodes,
    exposure_timing,
    max_drawdown_percent,
    sharpe,
    sharpe_bootstrap,
    shifted_timing,
)
from .paths import EVENT_CALENDAR, FED_FUNDS, WORKSPACE
from .strategies import BacktestConfig, BuyAndHoldStrategy, TrendStrategy

# Same run pipeline as the webapp and the regression tests (see quantlab/pipeline.py).
from .baselines import BASELINES, baseline_strategy, run_baseline
from .periods import build_periods, holdout_names
from .pipeline import (
    DataSpec,
    Period,
    PreparedPeriod,
    backtest_config,
    data_spec,
    prepare_periods,
    run_config_periods,
)


def _tuning_periods(cfg: dict[str, Any], *, with_holdout: list[str]) -> list[Period]:
    """The config's periods, without the holdouts except those named in `with_holdout`.

    Holdout periods are not even run while tuning, so their results can't steer
    decisions. --with-holdout is for the final check of a frozen candidate; holdouts
    are named one by one, so checking one never spends another.
    """
    holdout = holdout_names(cfg)
    unknown = [name for name in with_holdout if name not in holdout]
    if unknown:
        raise ValueError(f"Unknown holdout {unknown} (holdouts in this config: {holdout})")
    return [p for p in build_periods(cfg) if p[0] not in holdout or p[0] in with_holdout]


def _check_holdouts_unmoved(
    periods: list[Period], *, unscored: list[str], holdouts: list[Period], with_holdout: list[str]
) -> None:
    """Raise if a sweep candidate's `periods` run the base config's holdout dates.

    Opening a holdout (--with-holdout) shows its result and nothing more: its dates may run only in
    a period the candidate doesn't score (`unscored`). Closed holdout dates may not run at all.
    """
    for name, start, end in periods:
        for h_name, h_start, h_end in holdouts:
            shown_only = h_name in with_holdout and name in unscored
            if start <= h_end and h_start <= end and not shown_only:
                raise ValueError(
                    f"A candidate would run {name} ({start}..{end}), inside the holdout {h_name} "
                    f"({h_start}..{h_end}); a sweep can't move the holdouts"
                )


@dataclass(frozen=True)
class CandidateScore:
    ok: bool
    sum_pnl: float
    worst_maxdd: float
    avg_sharpe: float
    # If constraint violated, how far over the cap (positive number)
    maxdd_violation: float


def _rank_key(score: CandidateScore) -> tuple[bool, float, float, float]:
    """Sweep order, best first: within the drawdown cap, then the smallest overshoot of it,
    then the highest total return, then the highest average Sharpe (none last)."""
    avg_sharpe = score.avg_sharpe if math.isfinite(score.avg_sharpe) else -math.inf
    return (not score.ok, score.maxdd_violation, -score.sum_pnl, -avg_sharpe)


def _set_in(cfg: dict[str, Any], dotted_key: str, value: Any) -> None:
    """Set a value in a nested dict/list structure using dotted path.

    Supports both dict keys and list indices.

    Examples
    --------
    _set_in(cfg, "a.b.c", 1)
    _set_in(cfg, "pipeline.0.params.sep_k", 0.05)
    """

    parts = dotted_key.split(".")
    cur: Any = cfg

    for i, k in enumerate(parts[:-1]):
        nxt = parts[i + 1]
        # List indexing
        if isinstance(cur, list):
            if not k.isdigit():
                raise TypeError(f"Expected list index at {'.'.join(parts[:i+1])}, got key {k!r}")
            idx = int(k)
            while len(cur) <= idx:
                cur.append({})
            if cur[idx] is None:
                cur[idx] = {}
            cur = cur[idx]
            continue

        # Dict key
        if not isinstance(cur, dict):
            raise TypeError(f"Cannot descend into non-container at {'.'.join(parts[:i])}: {type(cur)}")

        if k not in cur or not isinstance(cur[k], (dict, list)):
            # Decide whether next container should be list or dict
            cur[k] = [] if str(nxt).isdigit() else {}

        cur = cur[k]

    last = parts[-1]
    if isinstance(cur, list):
        if not last.isdigit():
            raise TypeError(f"Expected list index at {dotted_key!r}, got {last!r}")
        idx = int(last)
        while len(cur) <= idx:
            cur.append(None)
        cur[idx] = value
        return

    if not isinstance(cur, dict):
        raise TypeError(f"Cannot set value on non-dict at {dotted_key!r}: {type(cur)}")

    cur[last] = value


def _get_in(cfg: dict[str, Any], dotted_key: str) -> Any:
    """Get a value from a nested dict/list structure using dotted path."""
    parts = dotted_key.split(".")
    cur: Any = cfg
    for k in parts:
        if isinstance(cur, list):
            if not str(k).isdigit():
                return None
            idx = int(k)
            if idx < 0 or idx >= len(cur):
                return None
            cur = cur[idx]
            continue

        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


class IncompleteScore(ValueError):
    """A missing or invalid scored period would make the candidate incomparable."""


def _period_stats(
    bt: pd.DataFrame, *, initial_capital: float, bootstrap: bool
) -> tuple[float, float, float, float, float]:
    """Return (pnl_percent, maxdd_percent, sharpe, sharpe_ci_lo, sharpe_ci_hi).

    Sharpe is computed canonically on daily returns derived from equity.
    """
    eq = bt["equity"].astype(float)

    pnl = (float(eq.iloc[-1]) / float(initial_capital) - 1.0) * 100.0
    maxdd = max_drawdown_percent(eq)
    s = float(sharpe(eq))
    s_ci = sharpe_bootstrap(eq) if bootstrap else {}
    s_lo = float(s_ci.get("lo", float("nan")))
    s_hi = float(s_ci.get("hi", float("nan")))
    return pnl, maxdd, s, s_lo, s_hi


def _score_candidate(
    period_dfs: dict[str, pd.DataFrame],
    *,
    dd_cap_percent: float,
    initial_capital: float,
    score_exclude: list[str] | set[str] | None = None,
    bootstrap: bool = True,
) -> tuple[CandidateScore, pd.DataFrame]:
    """Score a candidate across periods.

    `score_exclude` removes matching period names from the objective/constraints,
    but the returned dataframe still includes all periods (with a `scored` flag)
    for transparency.
    """

    exclude = set(score_exclude or [])
    if not period_dfs.keys() - exclude:
        raise IncompleteScore("No scored periods")

    rows = []
    sum_pnl = 0.0
    maxdds = []
    sharpes = []

    for name, bt in period_dfs.items():
        scored = name not in exclude
        if bt is None or bt.empty or "equity" not in bt or not np.isfinite(bt["equity"].to_numpy(dtype=float)).all():
            if scored:
                raise IncompleteScore(f"Period {name!r}: empty, missing or non-finite equity")
            pnl = maxdd = s = s_lo = s_hi = float("nan")
        else:
            pnl, maxdd, s, s_lo, s_hi = _period_stats(bt, initial_capital=initial_capital, bootstrap=bootstrap)

        rows.append(
            {
                "period": name,
                "pnl_percent": pnl,
                "maxdd_percent": maxdd,
                "sharpe": s,
                "sharpe_ci_lo": s_lo,
                "sharpe_ci_hi": s_hi,
                "scored": bool(scored),
            }
        )

        if not scored:
            continue

        if not (math.isfinite(pnl) and math.isfinite(maxdd)):
            raise IncompleteScore(f"Period {name!r}: non-finite P&L or drawdown")
        sum_pnl += pnl
        maxdds.append(maxdd)
        # A flat but complete run legitimately has no Sharpe.
        if np.isfinite(s):
            sharpes.append(float(s))

    worst_maxdd = min(maxdds)
    avg_sh = float(np.mean(sharpes)) if sharpes else float("nan")

    # MaxDD is negative (e.g. -22). Cap is positive percent (e.g. 20).
    ok = (np.isfinite(worst_maxdd) and worst_maxdd >= -abs(dd_cap_percent))
    violation = 0.0
    if not ok and np.isfinite(worst_maxdd):
        violation = abs(worst_maxdd) - abs(dd_cap_percent)

    score = CandidateScore(
        ok=bool(ok),
        sum_pnl=float(sum_pnl),
        worst_maxdd=float(worst_maxdd),
        avg_sharpe=float(avg_sh),
        maxdd_violation=float(violation),
    )

    df = pd.DataFrame(rows)

    # Totals row is the *score total* (i.e. excludes holdout periods).
    df_tot = pd.DataFrame(
        [
            {
                "period": "TOTAL",
                "pnl_percent": score.sum_pnl,
                "maxdd_percent": score.worst_maxdd,
                "sharpe": score.avg_sharpe,
                "sharpe_ci_lo": float("nan"),
                "sharpe_ci_hi": float("nan"),
                "scored": True,
            }
        ]
    )
    df = pd.concat([df, df_tot], ignore_index=True)
    return score, df


def _run_and_score(
    cfg: dict[str, Any],
    prepared: list[PreparedPeriod],
    *,
    initial_capital: float,
    dd_cap_percent: float,
    baseline: str | None = None,
    bootstrap: bool = True,
) -> tuple[CandidateScore, pd.DataFrame]:
    """Simulate `cfg` (or a baseline on its periods and costs) and score it, both on the same starting balance."""
    bt_config = replace(backtest_config(cfg), initial_capital=initial_capital)
    if baseline:
        period_dfs = run_baseline(baseline, cfg, prepared=prepared, bt_config=bt_config)
    else:
        period_dfs = run_config_periods(cfg, prepared=prepared, bt_config=bt_config)
    exclude = set(holdout_names(cfg))
    expected = {name for name, _, _ in build_periods(cfg)} - exclude
    actual = period_dfs.keys() - exclude
    if expected != actual:
        raise IncompleteScore(f"Expected scored periods {sorted(expected)}, got {sorted(actual)}")
    return _score_candidate(
        period_dfs,
        dd_cap_percent=dd_cap_percent,
        initial_capital=bt_config.initial_capital,
        score_exclude=exclude,
        bootstrap=bootstrap,
    )


def _positive_number(value: Any) -> float:
    x = float(value)
    if not 0 < x < math.inf:
        raise ValueError(f"must be a positive number, got {value!r}")
    return x


def _load_config(path: str | Path, mode: str = "") -> dict[str, Any]:
    """Read and validate a config; `mode` (three_block|yearly) overrides periods.mode."""
    from .configs.schema import validate_config_dict

    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    if mode in {"three_block", "yearly"}:
        cfg = {**cfg, "periods": {**(cfg.get("periods") or {}), "mode": mode}}
    return validate_config_dict(cfg)


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def _git_commit() -> tuple[str | None, bool | None]:
    """The checkout's commit, and whether src/ or data/ differ from it (None, None outside git)."""

    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=WORKSPACE, capture_output=True, text=True, check=True).stdout.strip()

    try:
        return git("rev-parse", "--short=7", "HEAD"), bool(git("status", "--porcelain", "--", "src", "data"))
    except (OSError, subprocess.CalledProcessError):
        return None, None


def _calendar_and_rates_sha256(last_bar: pd.Timestamp) -> str:
    """Fingerprint of the event calendar and fed funds rows dated up to `last_bar` (later rows can't matter)."""
    out = hashlib.sha256()
    for path in (EVENT_CALENDAR, FED_FUNDS):  # both start each row with its date
        rows = path.read_text(encoding="utf-8").splitlines()[1:]
        out.update("\n".join([path.name, *(r for r in rows if r[:10] <= f"{last_bar:%Y-%m-%d}")]).encode())
    return out.hexdigest()[:12]


def _config_hash(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:12]


def _run_details(cfg: dict[str, Any], prepared_sets: Iterable[list[PreparedPeriod]]) -> dict[str, Any]:
    """What a result depends on: the code (commit), the config, the price data, the calendar and the rates."""
    commit, dirty = _git_commit()
    data = hashlib.sha256()
    last_bar = None
    for prepared in prepared_sets:
        for p in prepared:
            for obj in (p.prices, *(v for v in p.context.values() if v is not None)):
                data.update(pd.util.hash_pandas_object(obj).to_numpy().tobytes())
            last_bar = p.prices.index[-1] if last_bar is None else max(last_bar, p.prices.index[-1])
    return {
        "commit": commit,
        "dirty": dirty,
        "config_sha256": _config_hash(cfg),
        "data_sha256": data.hexdigest()[:12],
        "data_end": None if last_bar is None else last_bar.isoformat(),
        "calendar_rates_sha256": None if last_bar is None else _calendar_and_rates_sha256(last_bar),
    }


def _details_line(run: dict[str, Any]) -> str:
    commit = run["commit"] or "unknown"
    if run["dirty"]:
        commit += " (uncommitted changes)"
    return (
        f"commit {commit} | config {run['config_sha256']} | data {run['data_sha256']}, to {run['data_end']}"
        f" | calendar+rates {run['calendar_rates_sha256']}" + (" | gold mirrored" if "mirror" in run else "")
    )


def _strict(obj: Any) -> Any:
    """A copy that strict JSON accepts: NaN and infinities become null, numpy scalars plain."""
    if isinstance(obj, dict):
        return {str(k): _strict(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_strict(v) for v in obj]
    if isinstance(obj, np.generic):
        obj = obj.item()
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj


def _emit(args: argparse.Namespace, *, payload: dict[str, Any], text: str) -> None:
    if args.format == "text":
        print(text)
    else:
        print(json.dumps(_strict(payload), indent=2, sort_keys=True, allow_nan=False))


def _logger(args: argparse.Namespace) -> Callable[[str], None]:
    """Progress messages: on stdout with --format text, else on stderr (stdout stays JSON)."""
    stream = sys.stdout if args.format == "text" else sys.stderr
    return lambda msg: print(msg, file=stream, flush=True)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_run(args: argparse.Namespace) -> int:
    cfg = _load_config(args.config, args.mode)
    strategy = baseline_strategy(args.baseline) if args.baseline else None
    prepared = prepare_periods(cfg, _tuning_periods(cfg, with_holdout=args.with_holdout), strategy=strategy)

    score_exclude = holdout_names(cfg)
    score, results_df = _run_and_score(
        cfg, prepared, initial_capital=args.initial_capital, dd_cap_percent=float(args.dd_cap), baseline=args.baseline
    )
    run = _run_details(cfg, [prepared])
    baseline_costs = "no costs" if args.baseline == "buy_and_hold" else "with its costs"

    text = (
        (f"Baseline {args.baseline}, on the config's periods, {baseline_costs}\n\n" if args.baseline else "")
        + results_df.to_string(index=False)
        + "\n\n"
        + f"OK={score.ok}  sum_pnl={score.sum_pnl:.2f}%  worst_maxdd={score.worst_maxdd:.2f}%  avg_sharpe={score.avg_sharpe:.2f}"
    )
    not_run = [name for name in score_exclude if name not in args.with_holdout]
    if not_run:
        text += f"\nHoldout not run: {not_run} (--with-holdout NAME for the final check)"
    text += "\n" + _details_line(run)

    payload = {
        "kind": "run",
        "config_path": str(args.config),
        "baseline": args.baseline,
        "mode": (cfg.get("periods", {}) or {}).get("mode"),
        "dd_cap_percent": float(args.dd_cap),
        "initial_capital": float(args.initial_capital),
        "score": {
            "ok": bool(score.ok),
            "sum_pnl": float(score.sum_pnl),
            "worst_maxdd": float(score.worst_maxdd),
            "avg_sharpe": float(score.avg_sharpe),
            "maxdd_violation": float(score.maxdd_violation),
        },
        "periods": results_df.to_dict(orient="records"),
        "score_exclude": list(score_exclude),
        "with_holdout": list(args.with_holdout),
        "run": run,
    }

    _emit(args, payload=payload, text=text)

    return 0


def attribute_period(runs: dict[str, tuple[pd.DataFrame, BacktestConfig]], top: int) -> dict:
    """Use each run's own worst episodes as common windows for every run."""
    index = runs["base"][0].index
    if any(not bt.index.equals(index) for bt, _ in runs.values()):
        raise ValueError("Drawdown comparisons require identical bar timestamps")
    result = {}
    for reference, (bt, _) in runs.items():
        episodes = drawdown_episodes(bt["equity"], top)
        for episode in episodes:
            peak, trough = episode["peak"], episode["trough"]
            values = {
                name: attribute_window(frame.loc[peak:trough], config)
                for name, (frame, config) in runs.items()
            }
            episode["attribution"] = values
            if "variant" in values:
                episode["delta"] = {key: values["variant"][key] - values["base"][key] for key in values["base"]}
            for key in ("peak", "trough", "recovery"):
                if episode[key] is not None:
                    episode[key] = episode[key].isoformat()
        result[reference] = episodes
    return result


def _drawdown_text(payload: dict) -> str:
    def duration(hours: float) -> str:
        return f"{hours / 24:.1f}d" if hours >= 24 else f"{hours:.2f}h"

    lines = ["Peak to trough (UTC). Net USD = gross - commission - spread - swap."]
    if payload["overrides"]:
        changes = ", ".join(f"{k}={v}" for k, v in payload["overrides"].items())
        lines.append(f"Variant {payload['variant_sha256']}: {changes} | delta = variant - base")
    for period, refs in payload["periods"].items():
        shown = {}
        for name, episodes in refs.items():
            lines.append(f"\n{period} | {name} windows")
            if not episodes:
                lines.append("No drawdowns")
            for rank, ep in enumerate(episodes, 1):
                recovery = "open"
                if ep["recovery"] is not None:
                    recovery = f"{ep['recovery'][:16]} ({duration(ep['recovery_hours'])})"
                lines.append(
                    f"#{rank} {ep['drawdown_percent']:.2f}%  {ep['peak'][:16]} -> {ep['trough'][:16]} "
                    f"({duration(ep['decline_hours'])})  recovery {recovery}  underwater {duration(ep['underwater_hours'])}"
                )
                window = ep["peak"], ep["trough"]
                if window in shown:
                    lines.append(f"Same attribution as {shown[window]}")
                    continue
                shown[window] = f"{name} #{rank}"
                rows = dict(ep["attribution"])
                if "delta" in ep:
                    rows["delta"] = ep["delta"]
                table = pd.DataFrame.from_dict(rows, orient="index").rename(columns={
                    "start_equity": "start", "end_equity": "end", "gross_pnl": "gross",
                    "net_pnl": "net", "exposure_percent": "held%",
                })
                lines.append(table.to_string(float_format=lambda x: f"{x:.2f}"))
    return "\n".join(lines) + "\n\n" + _details_line(payload["run"])


def _drawdown_overrides(cfg: dict, items: list[str]) -> dict:
    """Only existing scalar settings can vary. Periods and data sources stay fixed."""
    overrides = {}
    for item in items:
        path, _, raw = item.partition("=")
        current = _get_in(cfg, path)
        if (
            not path.startswith(("trend.", "pipeline.", "time_filter.", "costs."))
            or type(current) not in (int, float, bool, str)
            or any(part.isdecimal() and part != str(int(part)) for part in path.split("."))
            or not raw or path in overrides
        ):
            raise ValueError(f"--set {item!r}: specify an existing strategy or cost parameter once as KEY=VALUE")
        value = yaml.safe_load(raw)
        if type(current) in (int, float):
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f"--set {item!r}: expected a finite number")
            if path.startswith("costs.") and value < 0:
                raise ValueError(f"--set {item!r}: costs must be nonnegative")
        elif type(value) is not type(current):
            raise ValueError(f"--set {item!r}: expected {type(current).__name__}")
        overrides[path] = value
    return overrides


def cmd_drawdown(args: argparse.Namespace) -> int:
    """Compare one optional variant on identical tuning bars, without changing config files."""
    from .configs.schema import validate_config_dict

    if args.top < 1:
        raise ValueError("--top must be positive")
    cfg = _load_config(args.config)
    periods = _tuning_periods(cfg, with_holdout=[])
    if not periods:
        raise ValueError("No tuning periods")
    configs = {"base": cfg}
    overrides = _drawdown_overrides(cfg, args.overrides)
    if overrides:
        variant = copy.deepcopy(cfg)
        for path, value in overrides.items():
            _set_in(variant, path, value)
        configs["variant"] = validate_config_dict(variant)
        if data_spec(configs["variant"], periods) != data_spec(cfg, periods):
            raise ValueError("Drawdown overrides must use the same market data")

    prepared = prepare_periods(cfg, periods)
    runs = {name: {} for name, _, _ in periods}
    for label, config in configs.items():
        settings = replace(backtest_config(config), initial_capital=args.initial_capital)
        frames = run_config_periods(config, prepared=prepared, bt_config=settings)
        if frames.keys() != runs.keys():
            raise IncompleteScore("Drawdown results do not match the tuning periods")
        for name, frame in frames.items():
            runs[name][label] = (frame, settings)

    payload = {
        "kind": "drawdown", "config_path": str(args.config), "run": _run_details(cfg, [prepared]),
        "top": args.top, "initial_capital": args.initial_capital, "overrides": overrides,
        "score_exclude": holdout_names(cfg), "with_holdout": [],
        "periods": {name: attribute_period(pair, args.top) for name, pair in runs.items()},
    }
    if overrides:
        payload["variant_sha256"] = _config_hash(configs["variant"])
    _emit(args, payload=payload, text=_drawdown_text(payload) if args.format == "text" else "")
    return 0


def _year_windows(index: pd.DatetimeIndex) -> dict[str, slice]:
    """Each calendar year's bars, opened by the close before them: every price change falls in one year."""
    years = index.year
    return {
        str(y): slice(max(years.searchsorted(y) - 1, 0), years.searchsorted(y, side="right")) for y in years.unique()
    }


def timing_period(runs: dict[str, pd.DataFrame], prices: pd.Series, config: BacktestConfig) -> dict:
    """Split each run's gross P&L over the period and its years, next to a passive holding.

    The runs' gross, costs and net add up across the years. The passive row does not: each window has its
    own holding, resized to the strategy's average ounces there (flat time included). It is already held at
    the opening close and stays held, so it pays swap but no commission or spread.
    """
    index = runs["strategy"].index
    prices = prices.loc[index]
    windows = {}
    for label, bars in {"total": slice(None), **_year_windows(index)}.items():
        px = prices.iloc[bars]
        rows = {run: exposure_timing(bt.iloc[bars], px, config) for run, bt in runs.items()}
        lots = rows["strategy"]["avg_units"] / config.contract_size_per_lot
        constant = replace(config, lag=0, leverage=None, lot_per_size=lots)
        held = BuyAndHoldStrategy().run_backtest(px, config=constant).df
        windows[label] = {**rows, "passive": exposure_timing(held, px, config)}
    total, *years = windows.values()
    # Each year has its own average, so holding more in stronger years is timing only at period level.
    between = {run: total[run]["timing_pnl"] - sum(y[run]["timing_pnl"] for y in years) for run in runs}
    return {"windows": windows, "timing_between_years": between}


def _first_evaluation_bar(p: PreparedPeriod) -> pd.Series:
    """The period's first close after its warm-up, as a one-row series."""
    return p.prices[p.prices.index >= pd.Timestamp(p.start, tz="UTC")].head(1)


def mirror_period(p: PreparedPeriod) -> PreparedPeriod:
    """The period's gold mirrored in its first evaluation close P0: every price P becomes P0^2 / P.

    Warm-up included, so log returns change sign everywhere and the period opens at the same price.
    A 15m bar's new high is the mirrored low and its new low the mirrored high. Timestamps and other
    columns stay. A gate reading silver or EUR/USD would see them unmirrored, so that is refused.
    """
    if any(p.context.get(k) is not None for k in ("prices_xag", "prices_eur")):
        raise ValueError(f"{p.name}: can't mirror gold for gates that read other assets")
    p0 = float(_first_evaluation_bar(p).iloc[0])
    context = dict(p.context)
    if (bars := context.get("bars_15m")) is not None:
        flip = {"open": "open", "high": "low", "low": "high", "close": "close"}
        context["bars_15m"] = bars.assign(**{new: p0**2 / bars[old] for new, old in flip.items()})
    return replace(p, prices=p0**2 / p.prices, context=context)


def shift_period(runs: dict[str, pd.DataFrame], prices: pd.Series, shifts: int, rng: np.random.Generator) -> dict:
    """Compare the runs' timing with circular shifts inside the period, each year and each quarter.

    The period is one block, so it takes every offset (exact). Years and quarters draw `shifts` random
    combinations of their own offsets.
    """
    index = runs["strategy"].index
    oz = pd.DataFrame({run: bt["contract_units"].to_numpy()[:-1] for run, bt in runs.items()})
    oz["gate increment"] = oz["gated 1 oz"] - oz["MA crossover"]
    moves = np.diff(prices.loc[index].to_numpy())
    ends = index[1:]  # a price change belongs to the block in which it ends
    years = ends.year.to_numpy()
    glob = shifted_timing(oz, moves, np.zeros(len(ends), int), None, None)
    annual = shifted_timing(oz, moves, years, shifts, rng)
    quarterly = shifted_timing(oz, moves, 10 * years + ends.quarter, shifts, rng)
    return {"global": {"total": glob["total"]}, "annual": annual, "quarterly": {"total": quarterly["total"]}}


def _shift_text(study: dict) -> str:
    columns = ["actual", "median", "p5", "p95", "p99", "percentile", "exceedance"]
    lines = [
        "\nTiming against circular shifts of the executed positions, USD. Global: every offset (exact).",
        f"Annual and quarterly: {study['replicates']} random combinations of each block's offsets (seed {study['seed']}).",
        "Each scope measures timing from its own blocks' average oz. Gate increment = gated 1 oz - MA crossover.",
        "Descriptive: the rules were chosen on these years, so a high percentile is not a p-value.",
    ]
    for name, scopes in study["periods"].items():
        rows = {
            (scope, label, run): row
            for scope, blocks in scopes.items()
            for label in sorted(blocks, key=lambda b: (b != "total", b))
            for run, row in blocks[label].items()
        }
        table = pd.DataFrame.from_dict(rows, orient="index")[columns].round(4) + 0
        formats = dict.fromkeys(columns, "{:.2f}".format) | {"exceedance": "{:.4f}".format}
        lines += [f"\n{name}", table.to_string(formatters=formats)]
    return "\n".join(lines)


def _timing_text(payload: dict) -> str:
    columns = {
        "avg_units": "avg oz", "exposure_percent": "long%", "price_change": "gold $", "exposure_pnl": "exposure",
        "timing_pnl": "timing", "gross_pnl": "gross", "commission": "comm.", "spread": "spread", "swap": "swap",
        "net_pnl": "net", "trades": "trades",
    }
    lines = [
        "USD. Gross = exposure (average oz x price change) + timing. Net = gross - commission - spread - swap.",
        "Passive is resized to the strategy's average oz in each window, so its years do not add up to the total.",
        "Timing is descriptive: the average oz and the price change are only known afterwards.",
    ]
    if "mirror" in payload["run"]:
        anchors = ", ".join(f"{name} {a['close']:.10g} at {a['time']}" for name, a in payload["run"]["mirror"].items())
        lines.insert(0, f"MIRRORED GOLD: every price P is P0^2 / P, P0 = each period's first evaluation close ({anchors}).")
    for name, period in payload["periods"].items():
        rows = {(label, run): row for label, window in period["windows"].items() for run, row in window.items()}
        table = pd.DataFrame.from_dict(rows, orient="index")[list(columns)].rename(columns=columns)
        table = table.round(2) + 0  # no "-0.00"
        between = ", ".join(f"{run} {usd:.2f}" for run, usd in period["timing_between_years"].items())
        lines += [f"\n{name}", table.to_string(float_format=lambda x: f"{x:.2f}"), f"Timing between years: {between}"]
    if "shifts" in payload:
        lines.append(_shift_text(payload["shifts"]))
    return "\n".join(lines) + "\n\n" + _details_line(payload["run"])


def cmd_timing(args: argparse.Namespace) -> int:
    """Average exposure and timing of the strategy, the strategy at 1 oz and its ungated signal.

    --shifts adds how their timing ranks among circular shifts of the same positions.
    --mirror runs them on gold mirrored in each period's first evaluation close (see mirror_period).
    """
    if args.shifts is not None and args.shifts < 1:
        raise ValueError("--shifts must be positive")
    cfg = _load_config(args.config)
    periods = _tuning_periods(cfg, with_holdout=[])
    if not periods:
        raise ValueError("No tuning periods")
    prepared = prepare_periods(cfg, periods)
    details = _run_details(cfg, [prepared])  # fingerprints the data as loaded
    if args.mirror:
        details["mirror"] = {
            p.name: {"time": bar.index[0].isoformat(), "close": float(bar.iloc[0])}
            for p in prepared for bar in [_first_evaluation_bar(p)]
        }
        prepared = [mirror_period(p) for p in prepared]
    settings = backtest_config(cfg)
    runs = {
        "strategy": run_config_periods(cfg, prepared=prepared, bt_config=settings),
        "gated 1 oz": run_config_periods(cfg, prepared=prepared, bt_config=replace(settings, max_size=1.0)),
        "MA crossover": run_config_periods(
            cfg, prepared=prepared, bt_config=settings, strategy=TrendStrategy(**cfg["trend"])
        ),
    }
    by_period = {p.name: {run: frames[p.name] for run, frames in runs.items()} for p in prepared}
    payload = {
        "kind": "timing", "config_path": str(args.config), "run": details,
        "score_exclude": holdout_names(cfg), "with_holdout": [],
        "periods": {p.name: timing_period(by_period[p.name], p.prices, settings) for p in prepared},
    }
    if args.shifts is not None:
        rng = np.random.default_rng(args.seed)
        payload["shifts"] = {
            "replicates": args.shifts, "seed": args.seed,
            "periods": {p.name: shift_period(by_period[p.name], p.prices, args.shifts, rng) for p in prepared},
        }
    _emit(args, payload=payload, text=_timing_text(payload) if args.format == "text" else "")
    return 0


SWEEP_KEYS = {"base", "mode", "kind", "grid", "n_candidates", "seed", "dd_cap_percent", "top_k", "initial_capital"}


def _period_rows(stats: pd.DataFrame) -> list[dict]:
    columns = ["period", "pnl_percent", "maxdd_percent", "sharpe", "scored"]
    return stats.loc[stats["period"] != "TOTAL", columns].to_dict(orient="records")


def _neighbourhood_sweep(args: argparse.Namespace, sweep: dict, cfg: dict) -> int:
    """Run every setting under the same costs in each scenario, in grid order."""
    from .configs.schema import validate_config_dict

    if args.with_holdout:
        raise ValueError("Neighbourhood sweeps use tuning periods only")
    if "mode" in sweep and sweep["mode"] not in ("three_block", "yearly"):
        raise ValueError("Unknown neighbourhood period mode")
    log = _logger(args)
    dd_cap = _positive_number(sweep.get("dd_cap_percent", args.dd_cap))
    capital = _positive_number(sweep.get("initial_capital", 1000.0))
    axes = sweep.get("grid")
    if not isinstance(axes, dict) or not axes or not all(isinstance(k, str) for k in axes):
        raise ValueError("Neighbourhood grid must map parameter paths to step and radius")
    centre = {k: _get_in(cfg, k) for k in sorted(axes)}
    grid = neighbourhood.expand_axes(axes, centre)
    extras = sweep.get("scenarios", {})
    if not isinstance(extras, dict) or "base" in extras:
        raise ValueError("Use named cost scenarios. The base scenario is included automatically")
    scenarios = {"base": {}, **extras}
    for name, changes in extras.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(changes, dict) or not changes:
            raise ValueError("Each scenario needs a name and cost overrides")
        for path, value in changes.items():
            if not isinstance(path, str) or not path.startswith("costs.") or type(_get_in(cfg, path)) not in (int, float):
                raise ValueError(f"{name}: {path} must be an existing numeric cost")
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{name}: {path} must be a nonnegative finite cost")

    # Only numeric strategy settings and costs vary. Verify that every point
    # uses the same inputs before reusing the prepared periods.
    periods = _tuning_periods(cfg, with_holdout=[])
    spec = data_spec(cfg, periods)
    size = math.prod(map(len, grid.values()))
    count = size * len(scenarios)
    log(f"Running {size} settings x {len(scenarios)} cost scenarios...")
    prepared = prepare_periods(cfg, periods)
    results = {}
    for name, overrides in scenarios.items():
        points = []
        for i, combo in enumerate(product(*grid.values()), 1):
            params = dict(zip(grid, combo, strict=True))
            candidate = copy.deepcopy(cfg)
            for path, value in {**params, **overrides}.items():
                _set_in(candidate, path, value)
            # Never silently change the denominator by skipping a bad point.
            try:
                candidate = validate_config_dict(candidate)
                if data_spec(candidate, periods) != spec:
                    raise ValueError("Neighbourhood parameters changed the data requirements")
                score, stats = _run_and_score(
                    candidate, prepared, initial_capital=capital, dd_cap_percent=dd_cap, bootstrap=False
                )
            except ValueError as exc:
                raise ValueError(f"{name} point {i} {params}: {exc}") from exc
            points.append({"i": i, **params, **asdict(score), "by_period": _period_rows(stats)})
            if args.progress and i % int(args.progress) == 0:
                log(f"{name}: {i}/{size} done")
        results[name] = {"overrides": overrides, "points": points, "summary": neighbourhood.summarise(points, dd_cap)}

    paired = zip(*(s["points"] for s in results.values()), strict=True)
    passed = sum(all(point["ok"] for point in group) for group in paired)
    run = _run_details(cfg, [prepared])
    payload = {
        "kind": "sweep", "sweep_kind": "neighbourhood", "sweep_path": str(args.sweep),
        "base": sweep["base"], "mode": cfg["periods"]["mode"], "run": run,
        "dd_cap_percent": dd_cap, "initial_capital": capital, "score_exclude": holdout_names(cfg),
        "with_holdout": [], "axes": axes, "grid": grid, "centre": centre, "centre_id": size // 2 + 1,
        "candidates": count, "points_per_scenario": size, "passed_all_scenarios": passed,
        "scenarios": results,
    }
    _emit(args, payload=payload, text=neighbourhood.summary_text(payload) + "\n\n" + _details_line(run))
    return 0


def _sample_combos(grid: dict[str, list[Any]], n: int, *, seed: int) -> list[tuple[Any, ...]]:
    """`n` distinct random combinations of the grid's values (all of them if there are fewer).

    The same grid, n and seed give the same combinations, in the order of sorted(grid): the
    keys' order in the sweep file doesn't matter, so a sample replays from the JSON output
    (which sorts keys).
    """
    keys = sorted(grid)
    total = math.prod(len(grid[k]) for k in keys)
    combos = []
    for flat in random.Random(seed).sample(range(total), min(n, total)):
        combo = []
        for k in reversed(keys):  # flat index -> one index per key (the last key varies fastest)
            flat, i = divmod(flat, len(grid[k]))
            combo.append(grid[k][i])
        combos.append(tuple(reversed(combo)))
    return combos


def cmd_sweep(args: argparse.Namespace) -> int:
    from pydantic import ValidationError

    from .configs.schema import validate_config_dict

    log = _logger(args)
    sweep = yaml.safe_load(Path(args.sweep).read_text(encoding="utf-8")) or {}
    kind = str(sweep.get("kind") or "grid").strip().lower()
    is_neighbourhood = kind in {"neighbourhood", "neighborhood"}
    allowed = SWEEP_KEYS
    if is_neighbourhood:
        allowed = (SWEEP_KEYS - {"top_k", "seed", "n_candidates"}) | {"scenarios"}
    unknown = sorted(set(sweep) - allowed)
    if unknown:
        raise ValueError(f"Unknown sweep keys {unknown} (allowed: {sorted(allowed)})")

    base_path = sweep.get("base")
    if not base_path:
        raise ValueError("The sweep file must include 'base' pointing to a config yaml")
    base_cfg = _load_config(base_path, sweep.get("mode", ""))
    if is_neighbourhood:
        return _neighbourhood_sweep(args, sweep, base_cfg)

    dd_cap = float(sweep.get("dd_cap_percent", args.dd_cap))
    top_k = int(sweep.get("top_k", 10))
    if top_k <= 0:
        raise ValueError("top_k must be positive")
    initial_capital = _positive_number(sweep.get("initial_capital", 1000.0))

    grid: dict[str, list[Any]] = sweep.get("grid") or {}
    if not grid:
        raise ValueError("The sweep's grid is empty")
    not_lists = [k for k, v in grid.items() if not (isinstance(v, list) and v)]
    if not_lists:
        raise ValueError(f"Grid values must be non-empty lists: {not_lists}")
    keys = sorted(grid)  # as in _sample_combos: candidates don't depend on the file's key order

    seed = None
    if kind == "grid":
        combos = list(product(*(grid[k] for k in keys)))
    elif kind in {"sample", "random"}:
        n = int(sweep.get("n_candidates", 0) or 0)
        if n <= 0:
            raise ValueError("For kind=sample, set n_candidates > 0")
        seed = int(sweep.get("seed", 0))
        combos = _sample_combos(grid, n, seed=seed)
        if len(combos) < n:
            log(f"The grid has only {len(combos)} combinations; running all of them")
    else:
        raise ValueError(f"Unknown sweep kind: {kind!r} (use grid|sample|neighbourhood)")

    # Candidates may change the periods, but the base config's holdout dates stay out of every score.
    holdouts = [p for p in build_periods(base_cfg) if p[0] in holdout_names(base_cfg)]
    # Each candidate gets the data its own config reads; candidates that read the same share it.
    cache: dict[DataSpec, list[PreparedPeriod]] = {}
    results: list[tuple[CandidateScore, dict[str, Any]]] = []
    skipped_invalid = 0
    log(f"Running {len(combos)} candidates...")

    for idx, combo in enumerate(combos, 1):
        cfg = copy.deepcopy(base_cfg)
        for k, v in zip(keys, combo, strict=True):
            _set_in(cfg, k, v)

        # Validate mutated config (fail-fast on invalid candidates).
        try:
            cfg = validate_config_dict(cfg)
        except ValidationError as exc:
            log(f"Candidate {idx} skipped: {exc.errors()[0]['msg']}")
            skipped_invalid += 1
            continue

        periods = _tuning_periods(cfg, with_holdout=args.with_holdout)
        _check_holdouts_unmoved(
            periods, unscored=holdout_names(cfg), holdouts=holdouts, with_holdout=args.with_holdout
        )
        spec = data_spec(cfg, periods)
        if spec not in cache:
            log(f"Loading data: {len(periods)} periods, {spec.warmup_days} days of warm-up...")
            cache[spec] = prepare_periods(cfg, periods)

        try:
            score, stats = _run_and_score(
                cfg, cache[spec], initial_capital=initial_capital, dd_cap_percent=dd_cap, bootstrap=False
            )
        except IncompleteScore as exc:
            log(f"Candidate {idx} skipped: {exc}")
            skipped_invalid += 1
            continue
        detail = {}
        if args.per_period:
            detail["by_period"] = _period_rows(stats)
        results.append(
            (
                score,
                {
                    "i": idx,
                    **dict(zip(keys, combo, strict=True)),
                    "ok": score.ok,
                    "sum_pnl": score.sum_pnl,
                    "worst_maxdd": score.worst_maxdd,
                    "avg_sharpe": score.avg_sharpe,
                    "maxdd_violation": score.maxdd_violation,
                    **detail,
                },
            )
        )

        if args.progress and (idx % int(args.progress) == 0):
            log(f"{idx}/{len(combos)} done...")

    if skipped_invalid:
        log(f"Skipped {skipped_invalid} invalid candidates")
    if not results:
        raise ValueError("Sweep has no valid candidates")

    results.sort(key=lambda r: _rank_key(r[0]))  # stable: ties keep the candidate order
    topk = [row for _, row in results[:top_k]]
    run = _run_details(base_cfg, cache.values())

    text = pd.DataFrame(topk).drop(columns="by_period", errors="ignore").to_string(index=False)
    if args.per_period:
        rows = [{"i": row["i"], **p} for row in topk for p in row["by_period"]]
        text += "\n\n" + pd.DataFrame(rows).to_string(index=False)
    text += "\n\n" + _details_line(run)
    payload = {
        "kind": "sweep",
        "sweep_path": str(args.sweep),
        "base": str(base_path),
        "mode": (base_cfg.get("periods", {}) or {}).get("mode"),
        "sweep_kind": kind,
        "grid": grid,
        "seed": seed,
        "candidates": len(combos),
        "skipped_invalid": skipped_invalid,
        "dd_cap_percent": float(dd_cap),
        "initial_capital": initial_capital,
        "top_k": int(top_k),
        "topk": topk,
        "score_exclude": holdout_names(base_cfg),
        "with_holdout": list(args.with_holdout),
        "run": run,
    }

    _emit(args, payload=payload, text=text)

    return 0


WITH_HOLDOUT_HELP = (
    "Also run these holdout periods, by name (e.g. 2026; still not scored). "
    "Only for the final check of a frozen candidate."
)

SWEEP_HELP = """\
Sweep file (YAML):
  base: src/quantlab/configs/research/current.yaml
  grid:                       # dotted config keys -> values to try
    trend.fast: [20, 30]
    pipeline.0.params.sep_k: [0.05, 0.07]
  kind: grid                  # grid (every combination) or sample (n_candidates of them)
  n_candidates: 50            # sample only
  seed: 0                     # sample only (default 0): same seed, same candidates
  dd_cap_percent: 20          # optional; default --dd-cap
  top_k: 10                   # optional
  initial_capital: 1000       # optional
  mode: three_block           # optional; three_block or yearly
Ranking: within the drawdown cap first, then total return, then average Sharpe.

For a complete sensitivity study use kind: neighbourhood and replace each
list in grid with {step: 2, radius: 2}. The centre comes from the base config.
Optional scenarios add named cost overrides. No ranking or holdouts.
See src/quantlab/configs/sweeps/v1_neighbourhood.yaml for a runnable example."""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="quantlab.rnd", description="Run, diagnose or sweep a strategy config")
    sub = ap.add_subparsers(dest="cmd", required=True)

    ap_run = sub.add_parser("run", help="Run a config once and print summary")
    ap_run.add_argument("--config", required=True, help="Path to YAML config")
    ap_run.add_argument(
        "--baseline",
        choices=sorted(BASELINES),
        help="Run this baseline (baselines.py) instead of the config's strategy, on the config's periods and costs (buy_and_hold: no costs)",
    )
    ap_run.add_argument("--mode", default="", help="Override periods.mode (three_block|yearly)")
    ap_run.add_argument("--dd-cap", type=float, default=20.0, help="MaxDD cap in percent (default 20)")
    ap_run.add_argument(
        "--initial-capital", type=_positive_number, default=1000.0, help="Starting balance per period (default 1000)"
    )
    ap_run.add_argument(
        "--format",
        default="json",
        choices=["json", "text"],
        help="Output format (default: json)",
    )
    ap_run.add_argument("--with-holdout", nargs="+", default=[], metavar="NAME", help=WITH_HOLDOUT_HELP)
    ap_run.set_defaults(func=cmd_run)

    ap_dd = sub.add_parser("drawdown", help="Attribute peak-to-trough losses on tuning periods only")
    ap_dd.add_argument("--config", required=True, help="Path to YAML config")
    ap_dd.add_argument("--top", type=int, default=5, help="Deepest episodes per period and config (default 5)")
    ap_dd.add_argument("--set", dest="overrides", action="append", default=[], metavar="KEY=VALUE",
                       help="Compare one variant, e.g. pipeline.1.params.min_closes=23 (repeatable)")
    ap_dd.add_argument("--initial-capital", type=_positive_number, default=1000.0, help="Starting balance per period")
    ap_dd.add_argument("--format", default="json", choices=["json", "text"])
    ap_dd.set_defaults(func=cmd_drawdown)

    ap_t = sub.add_parser("timing", help="Split gross P&L into average exposure and timing, on tuning periods only")
    ap_t.add_argument("--config", required=True, help="Path to YAML config")
    ap_t.add_argument("--shifts", type=int, metavar="N",
                      help="Also rank timing among circular shifts of the positions: all of them over each "
                      "period, N random combinations by year and by quarter, e.g. 10000")
    ap_t.add_argument("--seed", type=int, default=42, help="Seed for --shifts (default 42)")
    ap_t.add_argument("--mirror", action="store_true",
                      help="Run on gold mirrored in each period's first evaluation close (P0^2 / P)")
    ap_t.add_argument("--format", default="json", choices=["json", "text"])
    ap_t.set_defaults(func=cmd_timing)

    ap_sw = sub.add_parser(
        "sweep",
        help="Run a grid, sample or neighbourhood sweep from a sweep file",
        epilog=SWEEP_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap_sw.add_argument("--sweep", required=True, help="Path to the sweep file (YAML)")
    ap_sw.add_argument("--dd-cap", type=float, default=20.0, help="Default MaxDD cap if not set in YAML")
    ap_sw.add_argument(
        "--format",
        default="json",
        choices=["json", "text"],
        help="Output format (default: json)",
    )
    ap_sw.add_argument("--progress", default="", help="Print progress every N combos")
    ap_sw.add_argument("--per-period", action="store_true", help="Include each finalist's return, drawdown and Sharpe by period")
    ap_sw.add_argument("--with-holdout", nargs="+", default=[], metavar="NAME", help=WITH_HOLDOUT_HELP)
    ap_sw.set_defaults(func=cmd_sweep)

    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
