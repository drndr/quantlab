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


def test_optional_demo_overlap_warms_up_both_feeds(tmp_path, monkeypatch):
    cfg = validate_config_file(config.CONFIG_PATH)
    monkeypatch.setattr(runner, "DATA", tmp_path)
    cfg["roots"]["root_5m_ohlc"] = str(tmp_path / "duka")
    cfg["periods"]["warmup_days"] = 1
    assert runner.feed_comparison(cfg, "buy_and_hold") is None
    for root in (tmp_path / "duka", tmp_path / "icmarkets_5m_ohlc" / "ICMarketsEU-Demo"):
        folder = root / "XAUUSD" / "2026"
        folder.mkdir(parents=True)
        for day in ("2026-04-20", "2026-04-21", "2026-04-22"):
            times = pd.date_range(day + " 00:05", periods=5, freq="5min", tz="UTC")
            bars = pd.DataFrame(dict.fromkeys(["open", "high", "low", "close"], range(100, 105)), index=times)
            bars.rename_axis("ts").reset_index().to_parquet(folder / f"{day}.parquet")
    feeds = runner.feed_comparison(cfg, "buy_and_hold")
    assert feeds["shared"] == 5 and feeds["agreement"] == 100
    assert all(r.equity.iloc[0] == 1000 and r.total_costs == 0 for r in feeds["rows"])
    html = runner.report_robustness(
        periods={}, out_path=tmp_path / "report.html", title="Test", initial_capital=1000, feeds=feeds,
    ).read_text(encoding="utf-8")
    assert "2026 holdout" in html and "22 Apr 2026" in html and "showCurve(feedChart" in html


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
