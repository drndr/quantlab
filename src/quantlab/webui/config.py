"""What the explorer can run, and where each report goes.

    baselines   buy & hold, MA crossover, mean reversion (baselines.py), on current.yaml's
                periods and costs                         -> reports/baselines/<name>.html
    research    each stamped config in configs/research/  -> reports/research/<name>.html
    current     configs/research/current.yaml             -> reports/trend_based/current.html
"""

from dataclasses import dataclass
from pathlib import Path

from ..baselines import BASELINES
from ..paths import DATA_ROOTS, QUANTLAB, REPORTS, WORKSPACE  # noqa: F401  (re-exported for the webapp)

CONFIGS = QUANTLAB / "configs"
RESEARCH = CONFIGS / "research"
CONFIG_PATH = RESEARCH / "current.yaml"


@dataclass(frozen=True)
class StrategyInfo:
    """One entry in the explorer's list."""

    id: str
    name: str
    kind: str  # "baseline" (baselines.py) or "config" (runs a config file)
    report: Path  # the performance report; trades and robustness sit next to it
    config_path: Path = CONFIG_PATH  # baselines take the periods and costs from here


def get_strategies() -> dict[str, StrategyInfo]:
    """Baselines, then the research configs, then current.yaml."""
    out = {
        name: StrategyInfo(id=name, name=label, kind="baseline", report=REPORTS / "baselines" / f"{name}.html")
        for name, (label, _) in BASELINES.items()
    }
    for path in sorted(RESEARCH.glob("*.yaml")):
        if path == CONFIG_PATH:
            continue
        out[path.stem] = StrategyInfo(
            id=path.stem, name=path.stem, kind="config", report=REPORTS / "research" / f"{path.stem}.html",
            config_path=path,
        )
    out["current"] = StrategyInfo(
        id="current", name="Current (current.yaml)", kind="config", report=REPORTS / "trend_based" / "current.html"
    )
    return out
