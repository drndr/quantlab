"""The explorer's run: a failed trade breakdown is reported, and never leaves an older one behind."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import quantlab.webui.config as config
import quantlab.webui.runner as runner
from quantlab.configs.schema import validate_config_file
from quantlab.pipeline import PreparedPeriod


def test_robustness_shifts_holdouts_after_the_tuning_blocks(monkeypatch, tmp_path):
    cfg = validate_config_file(config.CONFIG_PATH)
    names = ["2020-2022", "2023-2025", "2019", "2026"]

    def prepare(cfg, periods, **kwargs):
        prepared = []
        for period in periods:
            idx = pd.date_range(period[1], periods=500, freq="5min", tz="UTC")
            prices = pd.Series(1500 + np.sin(np.arange(len(idx)) / 20), index=idx)
            prepared.append(PreparedPeriod(*period, prices, {}))
        return prepared

    monkeypatch.setattr(runner, "prepare_periods", prepare)
    data = runner.position_shifts(cfg, "ma_crossover")
    assert list(data) == names
    assert all(row["histogram"][0].sum() == 10_000 for row in data.values())
    html = runner.report_robustness(
        periods={}, out_path=tmp_path / "report.html", title="Test",
        initial_capital=1000, shifts=data, score_exclude=runner.holdout_names(cfg),
    ).read_text(encoding="utf-8")
    headings = [part.split("</h2>")[0] for part in html.split("<h2>")[1:]]
    assert headings == ["Yearly breakdown", "Monthly breakdown", "Profit concentration", "Position shifts"]
    assert f'{data["2020-2022"]["percentile"]:.1f}%' in html
    assert html.count('class="badge"') == 2
    for year in ("2019", "2026"):
        assert f'<h3>{year}<span class="badge">Holdout</span></h3>' in html


@pytest.mark.parametrize("fails", [False, True])
def test_a_failed_trade_breakdown_is_reported(fails: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    info = config.StrategyInfo("ma_crossover", "MA crossover", "baseline", tmp_path / "ma.html")
    monkeypatch.setattr(runner, "get_strategies", lambda: {info.id: info})
    monkeypatch.setattr(runner, "prepare_periods", lambda *a, **k: [])
    monkeypatch.setattr(runner, "run_baseline", lambda *a, **k: {})
    monkeypatch.setattr(runner, "report_periods_equity_only", lambda *, out_path, **k: out_path.write_text("new"))

    def trades_report(*, out_path: Path, **_: object) -> None:
        if fails:
            raise RuntimeError("no luck")
        out_path.write_text("new")

    monkeypatch.setattr(runner, "report_periods_trades_html", trades_report)
    trades = runner.get_report_path(info.id, kind="trades")
    trades.write_text("from an earlier run")

    ok, output, report = runner.run_backtest(info.id)
    assert ok and report.read_text() == "new"
    if fails:
        assert "Trade breakdown FAILED" in output and "no luck" in output and not trades.exists()
    else:
        assert "FAILED" not in output and trades.read_text() == "new"
