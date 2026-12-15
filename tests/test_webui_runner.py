"""The explorer's run: a failed trade breakdown is reported, and never leaves an older one behind."""

from __future__ import annotations

from pathlib import Path

import pytest

import quantlab.webui.config as config
import quantlab.webui.runner as runner


@pytest.mark.parametrize("fails", [False, True])
def test_a_failed_trade_breakdown_is_reported(fails: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    info = config.StrategyInfo("ma_crossover", "MA crossover", "baseline", tmp_path / "ma.html")
    monkeypatch.setattr(runner, "get_strategies", lambda: {info.id: info})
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
