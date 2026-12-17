from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from quantlab.reporting.generate_equity_report import report_periods_equity_only
from quantlab.reporting.generate_robustness_report import report_robustness
from quantlab.webui.templates import _saved_curves, _snapshot


def _toy_bt() -> pd.DataFrame:
    idx = pd.date_range("2025-01-01", periods=40, freq="5min")

    # Small random-ish walk, deterministic.
    prices = 100.0 + np.linspace(0.0, 1.0, len(idx))

    # One continuous long position segment.
    position = pd.Series([0.0] + [1.0] * (len(idx) - 1), index=idx)

    # Simple net returns: flat first bar, then constant small positive.
    r = pd.Series([0.0] + [0.0002] * (len(idx) - 1), index=idx)

    equity = (1000.0 * (1.0 + r).cumprod()).astype(float)

    return pd.DataFrame({"position": position, "returns_net": r, "equity": equity}, index=idx)


def test_bt_report_smoke_writes_html(tmp_path: Path) -> None:
    bt = _toy_bt()

    out = report_periods_equity_only(
        periods={"P": bt},
        out_path=tmp_path / "bt.html",
        title="Toy BT",
        initial_capital=1000.0,
    )

    assert out.exists()
    html = out.read_text(encoding="utf-8")

    # Basic sanity: title + key table headers.
    assert "Toy BT" in html
    assert "Sharpe" in html
    assert "Max DD" in html
    assert "PnL" in html


def test_bt_report_empty_period_does_not_crash(tmp_path: Path) -> None:
    out = report_periods_equity_only(
        periods={"EMPTY": pd.DataFrame()},
        out_path=tmp_path / "bt_empty.html",
        title="Empty",
        initial_capital=1000.0,
    )

    assert out.exists()
    html = out.read_text(encoding="utf-8")
    assert "Empty" in html
    assert "EMPTY" in html


def test_explorer_marks_holdouts_in_both_saved_reports(tmp_path: Path) -> None:
    cfg = {"periods": {"mode": "yearly", "score_exclude": ["2021"], "holdout": [
        {"name": "early", "start": "2018-01-01", "end": "2018-12-31"}
    ]}}
    path = tmp_path / "report.html"
    assert _snapshot(path, cfg) == []
    for render in (report_periods_equity_only, report_robustness):
        render(periods={"2020": _toy_bt(), "2021": _toy_bt(), "early": _toy_bt()}, out_path=path,
               title="Synthetic", initial_capital=1000, score_exclude=["early", "2021"])
        early, row, late = _snapshot(path, cfg)
        assert early["Period"] == "early" and late["Period"] == "2021"
        assert early["holdout"] and not row["holdout"] and late["holdout"]
        assert row["startYear"] == row["endYear"] == 2020
        assert row["Period"] == "2020" and row["PnL"] == "0.78%" and row["Max DD"] == "0.00%"
        assert {"Win Rate", "Sharpe", "# Trades", "vs B&H"} <= row.keys()


def test_curve_preserves_intraday_extremes_and_matches_its_report(tmp_path: Path) -> None:
    idx = pd.date_range("2024-01-01", periods=5000, freq="5min", tz="UTC")
    bt = pd.DataFrame({"equity": 1000.0, "position": 0.0, "returns_net": 0.0}, index=idx)
    bt.iloc[100:102, 0] = [1200, 900]
    report = report_periods_equity_only(
        periods={"A": bt, "B": bt}, out_path=tmp_path / "strategy.html", title="Toy BT",
        initial_capital=1000, score_exclude=["B"], save_preview=True,
    )
    html = report.read_text(encoding="utf-8")
    assert html.count('data-points=') == 2 and 'class="badge">Holdout' in html
    rows = [{"Period": "A"}, {"Period": "B"}, {"Period": "missing"}]
    curves = _saved_curves(report, rows)
    assert set(curves) == {"A", "B"}
    points = curves["A"]
    assert len(points) < len(bt)
    assert points[0][0] == idx[0].timestamp() and points[-1][0] == idx[-1].timestamp()
    assert max(p[1] for p in points) == 1200
    assert min(p[2] for p in points) == -25
    report.write_text("replaced", encoding="utf-8")
    assert _saved_curves(report, rows) == {}
