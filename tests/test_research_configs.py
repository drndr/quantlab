"""Only current.yaml is editable in configs/research/. Each stamp is pinned by its hash.

A changed strategy goes in a new file (trend_based_gates_v2.yaml) with a new line in STAMPS.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

from quantlab.baselines import BASELINES
from quantlab.configs.schema import validate_config_dict
from quantlab.paths import REPORTS
from quantlab.webui.config import RESEARCH, get_strategies
from quantlab.webui.runner import get_report_path

STAMPS = {
    "trend_based_gates_v1.yaml": "b7f88a015dbd1a2b478b1c17c711d8b17104e938ffd00c8283bea11f08fba5d2",
    "trend_based_gates_v3.yaml": "7232b1cadb800d17299b20bb56a400d73d7b62bb63c28e6fb70f39544fc1dc7a",
    "trend_based_gates_v4.yaml": "9368cbb73c33888399772635107b5bc31f9bc90df112d568c51818ef4a03b50e",
    "trend_based_gates_v5.yaml": "9c964c57ed0172e0258953d648f6724a6cd72682ba93867e4d930a7871c81b3c",
    "trend_based_gates_v6.yaml": "cb8860283ee57870d9ce0cff3fe4968f29410e545dc211987421ca4b1c9c0a1f",
}


def _sha256(path: Path) -> str:
    # read_text turns CRLF into LF, so a Windows checkout hashes the same as the repo.
    return hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()


def test_every_stamp_is_pinned_and_unchanged() -> None:
    assert {p.name: _sha256(p) for p in RESEARCH.glob("*.yaml") if p.name != "current.yaml"} == STAMPS


def test_research_configs_are_valid_configs() -> None:
    for name in ("current.yaml", *STAMPS):
        validate_config_dict(yaml.safe_load((RESEARCH / name).read_text(encoding="utf-8")))


def test_explorer_entries_and_report_paths() -> None:
    entries = get_strategies()
    stamps = {Path(name).stem for name in STAMPS}
    assert set(entries) == {*BASELINES, *stamps, "current"}
    assert entries["current"].config_path == RESEARCH / "current.yaml"

    assert get_report_path("ma_crossover") == REPORTS / "baselines" / "ma_crossover.html"
    assert get_report_path("trend_based_gates_v1", kind="trades") == REPORTS / "research" / "trend_based_gates_v1_trades.html"
    assert get_report_path("current", variant="robustness") == REPORTS / "research" / "current_robustness.html"
    assert entries["trend_based_gates_v1"].config_path == RESEARCH / "trend_based_gates_v1.yaml"
