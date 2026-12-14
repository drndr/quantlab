from __future__ import annotations

import pandas as pd

import quantlab.rnd as rnd


def test_set_in_get_in_roundtrip() -> None:
    cfg: dict = {}
    rnd._set_in(cfg, "a.b.c", 123)
    assert cfg == {"a": {"b": {"c": 123}}}
    assert rnd._get_in(cfg, "a.b.c") == 123
    assert rnd._get_in(cfg, "a.b") == {"c": 123}
    assert rnd._get_in(cfg, "a.x") is None


def test_set_in_supports_list_indices() -> None:
    cfg: dict = {}
    rnd._set_in(cfg, "pipeline.0.gate", "ema_sep")
    rnd._set_in(cfg, "pipeline.0.params.sep_k", 0.05)
    assert rnd._get_in(cfg, "pipeline.0.gate") == "ema_sep"
    assert rnd._get_in(cfg, "pipeline.0.params.sep_k") == 0.05
    assert isinstance(cfg["pipeline"], list)


def _score(ok: bool, pnl: float, sharpe: float = 1.0, violation: float = 0.0) -> rnd.CandidateScore:
    return rnd.CandidateScore(ok=ok, sum_pnl=pnl, worst_maxdd=-10, avg_sharpe=sharpe, maxdd_violation=violation)


def _best_first(*scores: rnd.CandidateScore) -> list[rnd.CandidateScore]:
    return sorted(scores, key=rnd._rank_key)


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


def test_score_candidate_basic() -> None:
    # Synthetic intraday equity; Sharpe is computed from daily closes.
    idx = pd.date_range("2025-01-01", periods=24 * 12 * 5, freq="5min", tz="UTC")  # 5 days

    bt1 = pd.DataFrame(
        {
            "equity": (1000.0 + pd.Series(range(len(idx)), index=idx) * 0.1).astype(float),
            "returns_net": 0.0,
            "position": 1.0,
        },
        index=idx,
    )

    bt2 = pd.DataFrame(
        {
            "equity": (1000.0 + pd.Series(range(len(idx)), index=idx) * 0.05).astype(float),
            "returns_net": 0.0,
            "position": 1.0,
        },
        index=idx,
    )

    score, results = rnd._score_candidate(
        {"p1": bt1, "p2": bt2},
        dd_cap_percent=20.0,
        initial_capital=1000.0,
    )

    # Has p1, p2, TOTAL
    assert set(results["period"].tolist()) == {"p1", "p2", "TOTAL"}

    # Feasible under cap (drawdown should be near 0 for monotonic equity)
    assert score.ok is True

    # Total pnl is sum of period pnls
    p1_pnl = float(results.loc[results["period"] == "p1", "pnl_percent"].iloc[0])
    p2_pnl = float(results.loc[results["period"] == "p2", "pnl_percent"].iloc[0])
    tot_pnl = float(results.loc[results["period"] == "TOTAL", "pnl_percent"].iloc[0])
    assert abs((p1_pnl + p2_pnl) - tot_pnl) < 1e-9
