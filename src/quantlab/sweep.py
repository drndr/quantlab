"""Rank grid and sampled candidates, or measure a full neighbourhood under paired cost scenarios.

The caller supplies the same backtest and scoring function for all three searches.
"""

from __future__ import annotations

import copy
import math
import random
from collections.abc import Callable
from dataclasses import asdict, dataclass
from decimal import Decimal
from itertools import product
from statistics import median
from typing import Any

from pydantic import ValidationError

from .configs.schema import validate_config_dict
from .periods import build_periods, holdout_names


@dataclass(frozen=True)
class CandidateScore:
    ok: bool
    sum_pnl: float
    worst_maxdd: float
    avg_sharpe: float
    # If constraint violated, how far over the cap (positive number)
    maxdd_violation: float


def rank_key(score: CandidateScore) -> tuple[bool, float, float, float]:
    """Sweep order, best first: within the drawdown cap, then the smallest overshoot of it,
    then the highest total return, then the highest average Sharpe (none last)."""
    avg_sharpe = score.avg_sharpe if math.isfinite(score.avg_sharpe) else -math.inf
    return (not score.ok, score.maxdd_violation, -score.sum_pnl, -avg_sharpe)


class IncompleteScore(ValueError):
    """A missing or invalid scored period would make the candidate incomparable."""


Evaluate = Callable[[dict], tuple[CandidateScore, list[dict]]]


def get_in(cfg: dict, path: str) -> Any:
    """Read dotted keys such as pipeline.0.params.sep_k."""
    value = cfg
    for key in path.split("."):
        if isinstance(value, dict):
            value = value.get(key)
        elif isinstance(value, list) and key.isdigit() and int(key) < len(value):
            value = value[int(key)]
        else:
            return None
    return value


def set_in(cfg: dict, path: str, value: Any) -> None:
    """Set a dotted key, creating missing containers for optional settings."""
    keys = path.split(".")
    obj = cfg
    for i, key in enumerate(keys):
        if isinstance(obj, list):
            if not key.isdigit():
                raise TypeError(f"Expected a list index at {path!r}, got {key!r}")
            key = int(key)
            while len(obj) <= key:
                obj.append(None)
        elif not isinstance(obj, dict):
            raise TypeError(f"Cannot descend into {'.'.join(keys[:i])}")
        if i == len(keys) - 1:
            obj[key] = value
            return
        if (isinstance(obj, dict) and key not in obj) or obj[key] is None:
            obj[key] = [] if keys[i + 1].isdigit() else {}
        obj = obj[key]


def _candidate(base: dict, changes: dict) -> dict:
    cfg = copy.deepcopy(base)
    for path, value in changes.items():
        set_in(cfg, path, value)
    return validate_config_dict(cfg)


def validate_spec(spec: dict) -> str:
    """Check the sweep file and return the search kind."""
    if not isinstance(spec, dict) or not spec.get("base"):
        raise ValueError("The sweep file must include 'base' pointing to a config yaml")
    kind = str(spec.get("kind", "grid")).strip().lower()
    if kind == "neighborhood":
        kind = "neighbourhood"
    if kind not in {"grid", "sample", "random", "neighbourhood"}:
        raise ValueError(f"Unknown sweep kind: {kind!r} (use grid|sample|neighbourhood)")
    allowed = {"base", "mode", "kind", "grid", "dd_cap_percent", "initial_capital"}
    allowed |= {"scenarios"} if kind == "neighbourhood" else {"top_k", "seed", "n_candidates"}
    unknown = set(spec) - allowed
    if unknown:
        raise ValueError(f"Unknown sweep keys {sorted(unknown)} (allowed: {sorted(allowed)})")
    if "mode" in spec and spec["mode"] not in ("three_block", "yearly"):
        raise ValueError("Sweep mode must be three_block or yearly")
    grid = spec.get("grid")
    if not isinstance(grid, dict) or not grid or not all(isinstance(k, str) for k in grid):
        raise ValueError("The sweep grid must map parameter paths to values")
    return kind


def _check_periods(base: dict, cfg: dict) -> None:
    """Warm-up can vary, but each candidate must score the same dates and respect the same holdouts."""
    if cfg["periods"] == base["periods"]:
        return
    original = build_periods(base)
    periods = build_periods(cfg)
    excluded = set(holdout_names(base))
    unscored = set(holdout_names(cfg))
    for name, start, end in periods:
        if name in unscored:
            continue
        for h_name, h_start, h_end in original:
            if h_name in excluded and start <= h_end and h_start <= end:
                raise ValueError(f"A candidate would run {name} ({start}..{end}) inside the holdout {h_name}")
    if periods != original or unscored != excluded:
        raise ValueError("Sweep candidates must keep the same scored periods and holdouts as the base config")


def sample_combos(grid: dict[str, list[Any]], n: int, *, seed: int) -> list[tuple[Any, ...]]:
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


def ranked(
    base: dict, spec: dict, kind: str, evaluate: Evaluate, *, log: Callable[[str], None], progress: int
) -> dict:
    """Rank valid candidates in descending order of merit, keeping grid order for ties."""
    grid = spec["grid"]
    top_k = int(spec.get("top_k", 10))
    if top_k <= 0:
        raise ValueError("top_k must be positive")
    bad = [k for k, v in grid.items() if not isinstance(v, list) or not v]
    if bad:
        raise ValueError(f"Grid values must be non-empty lists: {bad}")
    keys = sorted(grid)
    seed = None
    if kind == "grid":
        count = math.prod(len(grid[k]) for k in keys)
        combos = product(*(grid[k] for k in keys))
    else:
        n = int(spec.get("n_candidates", 0))
        if n <= 0:
            raise ValueError("For kind=sample, set n_candidates > 0")
        seed = int(spec.get("seed", 0))
        combos = sample_combos(grid, n, seed=seed)
        count = len(combos)
        if count < n:
            log(f"The grid has only {count} combinations, running all of them")

    results = []
    log(f"Running {count} candidates...")
    for i, combo in enumerate(combos, 1):
        params = dict(zip(keys, combo, strict=True))
        try:
            cfg = _candidate(base, params)
        except ValidationError as exc:
            log(f"Candidate {i} skipped: {exc.errors()[0]['msg']}")
            continue
        _check_periods(base, cfg)
        try:
            score, rows = evaluate(cfg)
        except IncompleteScore as exc:
            log(f"Candidate {i} skipped: {exc}")
            continue
        row = {"i": i, **params, **asdict(score)}
        if rows:
            row["by_period"] = rows
        results.append((rank_key(score), row))
        if progress and i % progress == 0:
            log(f"{i}/{count} done...")

    skipped = count - len(results)
    if skipped:
        log(f"Skipped {skipped} invalid candidates")
    if not results:
        raise ValueError("Sweep has no valid candidates")
    results.sort(key=lambda pair: pair[0])
    return {
        "grid": grid, "seed": seed, "candidates": count, "skipped_invalid": skipped,
        "top_k": top_k, "topk": [row for _, row in results[:top_k]],
    }


def expand_axes(axes: dict, centre: dict) -> dict[str, list]:
    """Generate an ordered axis around each existing numeric strategy setting."""
    grid = {}
    for path in sorted(axes):
        axis, value = axes[path], centre[path]
        if not path.startswith(("trend.", "pipeline.", "time_filter.")):
            raise ValueError(f"{path}: neighbourhood axes must be strategy parameters")
        # Two spellings of a list index (0 and 00) would vary the same parameter twice.
        if any(part.isdecimal() and part != str(int(part)) for part in path.split(".")):
            raise ValueError(f"{path}: use canonical list indices")
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"{path}: expected an existing numeric parameter")
        if not isinstance(axis, dict) or set(axis) != {"step", "radius"}:
            raise ValueError(f"{path}: specify step and radius")
        step, radius = axis["step"], axis["radius"]
        if type(radius) is not int or radius < 1:
            raise ValueError(f"{path}: radius must be a positive integer")
        if type(step) not in (int, float) or not math.isfinite(step) or step <= 0:
            raise ValueError(f"{path}: step must be positive and finite")
        if isinstance(value, int) and not float(step).is_integer():
            raise ValueError(f"{path}: integer parameters require an integer step")

        # Decimal spacing keeps 0.07 - 2 * 0.02 equal to the YAML literal 0.03.
        origin, delta = Decimal(str(value)), Decimal(str(step))
        values = [type(value)(origin + i * delta) for i in range(-radius, radius + 1)]
        if not all(map(math.isfinite, values)) or len(set(values)) != len(values):
            raise ValueError(f"{path}: step produces repeated or non-finite values")
        grid[path] = values
    return grid


def _summary(pnl: list[float], dd: list[float], cap: float) -> dict:
    mid = len(pnl) // 2
    return {
        "count": len(pnl),
        "passed": sum(x >= -cap for x in dd),
        "profitable": sum(x > 0 for x in pnl),
        "centre_pnl": pnl[mid],
        "centre_maxdd": dd[mid],
        "min_pnl": min(pnl),
        "median_pnl": median(pnl),
        "max_pnl": max(pnl),
        "median_maxdd": median(dd),
        "worst_maxdd": min(dd),
    }


def summarise(points: list[dict], cap: float) -> dict:
    """Each point has the same scored periods, in the same order. Include the centre."""
    total = _summary([p["sum_pnl"] for p in points], [p["worst_maxdd"] for p in points], cap)
    total["by_period"] = {
        rows[0]["period"]: _summary(
            [r["pnl_percent"] for r in rows], [r["maxdd_percent"] for r in rows], cap
        )
        for rows in zip(*(p["by_period"] for p in points), strict=True)
    }
    return total


def neighbourhood(
    base: dict, spec: dict, evaluate: Evaluate, *, dd_cap: float, log: Callable[[str], None], progress: int
) -> dict:
    """Run every setting under the same costs in each scenario, in grid order."""
    axes = spec["grid"]
    centre = {k: get_in(base, k) for k in sorted(axes)}
    grid = expand_axes(axes, centre)
    extras = spec.get("scenarios", {})
    if not isinstance(extras, dict) or "base" in extras:
        raise ValueError("Use named cost scenarios. The base scenario is included automatically")
    scenarios = {"base": {}, **extras}
    for name, changes in extras.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(changes, dict) or not changes:
            raise ValueError("Each scenario needs a name and cost overrides")
        for path, value in changes.items():
            if not isinstance(path, str) or not path.startswith("costs.") or type(get_in(base, path)) not in (int, float):
                raise ValueError(f"{name}: {path} must be an existing numeric cost")
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{name}: {path} must be a nonnegative finite cost")

    size = math.prod(map(len, grid.values()))
    log(f"Running {size} settings x {len(scenarios)} cost scenarios...")
    results = {}
    for name, overrides in scenarios.items():
        points = []
        for i, combo in enumerate(product(*grid.values()), 1):
            params = dict(zip(grid, combo, strict=True))
            # Dropping a point would change the denominator and break scenario pairing.
            try:
                score, rows = evaluate(_candidate(base, {**params, **overrides}))
            except ValueError as exc:
                raise ValueError(f"{name} point {i} {params}: {exc}") from exc
            points.append({"i": i, **params, **asdict(score), "by_period": rows})
            if progress and i % progress == 0:
                log(f"{name}: {i}/{size} done")
        results[name] = {"overrides": overrides, "points": points, "summary": summarise(points, dd_cap)}

    paired = zip(*(s["points"] for s in results.values()), strict=True)
    return {
        "axes": axes, "grid": grid, "centre": centre, "centre_id": size // 2 + 1,
        "candidates": size * len(scenarios), "points_per_scenario": size,
        "passed_all_scenarios": sum(all(point["ok"] for point in group) for group in paired),
        "scenarios": results,
    }


def summary_text(study: dict) -> str:
    lines = [
        "Centre  " + "  ".join(f"{key}={value}" for key, value in study["centre"].items()),
        f"Within {study['dd_cap_percent']:g}% drawdown in every scenario: "
        f"{study['passed_all_scenarios']}/{study['points_per_scenario']} (includes centre)",
    ]
    for name, scenario in study["scenarios"].items():
        total = scenario["summary"]
        costs = ", ".join(f"{key}={value}" for key, value in scenario["overrides"].items())
        lines += [f"\n{name}  {costs or 'Configured costs'}",
                  "Period             Cap    Centre P&L   Median P&L    P&L range          Centre DD    Worst DD"]
        for period, row in [*total["by_period"].items(), ("TOTAL", total)]:
            count = f"{row['passed']}/{row['count']}"
            lines.append(
                f"{period:<16} {count:>6} {row['centre_pnl']:11.2f}% {row['median_pnl']:11.2f}% "
                f"{row['min_pnl']:8.2f}..{row['max_pnl']:7.2f}% {row['centre_maxdd']:11.2f}% {row['worst_maxdd']:10.2f}%"
            )
    return "\n".join(lines)
