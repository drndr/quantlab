"""Symmetric parameter grids and summaries of complete, paired sweeps."""

from __future__ import annotations

import math
from decimal import Decimal
from statistics import median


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
