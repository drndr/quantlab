"""Parameter paths and ranking, independent of the CLI and market data."""

from __future__ import annotations

from quantlab import sweep


def test_set_in_get_in_roundtrip() -> None:
    cfg: dict = {}
    sweep.set_in(cfg, "a.b.c", 123)
    assert cfg == {"a": {"b": {"c": 123}}}
    assert sweep.get_in(cfg, "a.b.c") == 123
    assert sweep.get_in(cfg, "a.b") == {"c": 123}
    assert sweep.get_in(cfg, "a.x") is None


def test_set_in_supports_list_indices() -> None:
    cfg: dict = {}
    sweep.set_in(cfg, "pipeline.0.gate", "ema_sep")
    sweep.set_in(cfg, "pipeline.0.params.sep_k", 0.05)
    assert sweep.get_in(cfg, "pipeline.0.gate") == "ema_sep"
    assert sweep.get_in(cfg, "pipeline.0.params.sep_k") == 0.05
    assert isinstance(cfg["pipeline"], list)


def _score(ok: bool, pnl: float, sharpe: float = 1.0, violation: float = 0.0) -> sweep.CandidateScore:
    return sweep.CandidateScore(ok=ok, sum_pnl=pnl, worst_maxdd=-10, avg_sharpe=sharpe, maxdd_violation=violation)


def _best_first(*scores: sweep.CandidateScore) -> list[sweep.CandidateScore]:
    return sorted(scores, key=sweep.rank_key)


def test_rank_feasible_beats_infeasible() -> None:
    feasible, over_cap = _score(True, -1, sharpe=-1), _score(False, 999, sharpe=10, violation=30)
    assert _best_first(over_cap, feasible) == [feasible, over_cap]


def test_rank_infeasible_smaller_violation_wins() -> None:
    near, far = _score(False, 10, violation=5), _score(False, 999, violation=10)
    assert _best_first(far, near) == [near, far]


def test_rank_return_then_sharpe() -> None:
    low, high, high_sharper = _score(True, 10, sharpe=3), _score(True, 20, sharpe=1), _score(True, 20, sharpe=2)
    no_sharpe = _score(True, 20, sharpe=float("nan"))
    assert _best_first(low, no_sharpe, high, high_sharper) == [high_sharper, high, no_sharpe, low]
