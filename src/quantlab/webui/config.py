"""What the explorer can run, and where each report goes.

    baselines   buy & hold, MA crossover, mean reversion (baselines.py), on current.yaml's
                periods and costs                         -> reports/baselines/<name>.html
    research    stamps and current.yaml in configs/research/ -> reports/research/<name>.html
"""

from dataclasses import dataclass
from pathlib import Path

from ..baselines import BASELINES
from ..periods import build_periods
from ..pipeline import Period
from ..reporting.report_common import ALL_YEARS
from ..paths import DATA_ROOTS, QUANTLAB, REPORTS, WORKSPACE  # noqa: F401  (re-exported for the webapp)

CONFIGS = QUANTLAB / "configs"
RESEARCH = CONFIGS / "research"
CONFIG_PATH = RESEARCH / "current.yaml"


def performance_periods(cfg: dict) -> list[Period]:
    """Only the Explorer runs the entire configured span as a single account."""
    blocks = build_periods(cfg)
    start = min(p[1] for p in blocks)
    end = max(p[2] for p in blocks)
    return [(ALL_YEARS, start, end), *blocks]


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
    stamps = sorted(path for path in RESEARCH.glob("*.yaml") if path != CONFIG_PATH)
    for path in [*stamps, CONFIG_PATH]:
        out[path.stem] = StrategyInfo(
            id=path.stem,
            name="Current (current.yaml)" if path == CONFIG_PATH else path.stem,
            kind="config",
            report=REPORTS / "research" / f"{path.stem}.html",
            config_path=path,
        )
    return out
