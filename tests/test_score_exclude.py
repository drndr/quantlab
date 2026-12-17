import pandas as pd
import pytest

from quantlab.rnd import _score_candidate


def _bt(eq_vals):
    # Minimal bt df for scoring
    idx = pd.date_range("2020-01-01", periods=len(eq_vals), freq="D")
    return pd.DataFrame({"equity": eq_vals}, index=idx)


def test_score_sums_tuning_periods_and_excludes_holdout_from_drawdown_cap():
    period_dfs = {
        "A": _bt([1000, 1100]),
        "B": _bt([1000, 950]),
        "holdout": _bt([1000, 500, 2000]),  # breaches the cap before recovering
    }
    score, df = _score_candidate(period_dfs, dd_cap_percent=20.0, initial_capital=1000.0, score_exclude=["holdout"])
    rows = df.set_index("period")
    assert score.ok and score.worst_maxdd == pytest.approx(-5)
    assert score.sum_pnl == pytest.approx(5)
    assert rows["pnl_percent"].to_dict() == pytest.approx({"A": 10, "B": -5, "holdout": 100, "TOTAL": 5})
    assert rows.loc[["A", "B", "holdout"], "scored"].tolist() == [True, True, False]


@pytest.mark.parametrize("bad", [None, _bt([]), _bt([1000, float("nan"), 1010]), _bt([1000, float("inf")])])
def test_bad_equity_only_invalidates_scored_periods(bad):
    frames = {"A": _bt([1000, 1000]), "B": bad}
    with pytest.raises(ValueError, match="Period 'B'"):
        _score_candidate(frames, dd_cap_percent=20, initial_capital=1000)
    score, _ = _score_candidate(frames, dd_cap_percent=20, initial_capital=1000, score_exclude=["B"])
    assert score.ok and score.sum_pnl == 0


def test_no_scored_periods_rejected():
    with pytest.raises(ValueError, match="No scored periods"):
        _score_candidate({"A": _bt([1000])}, dd_cap_percent=20, initial_capital=1000, score_exclude=["A"])
