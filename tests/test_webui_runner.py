"""The explorer's run: a failed trade breakdown is reported, and never leaves an older one behind."""

from __future__ import annotations

import json
from html import unescape
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import quantlab.webui.config as config
import quantlab.webui.runner as runner
from quantlab.configs.schema import validate_config_file
from quantlab.pipeline import PreparedPeriod
from quantlab.periods import tuning_periods


@pytest.mark.parametrize("baseline", [None, "buy_and_hold", "ma_crossover", "mean_reversion"])
def test_monthly_starts_match_independent_runs(monkeypatch, baseline):
    import quantlab.pipeline as pipeline

    cfg = validate_config_file(config.CONFIG_PATH)
    cfg["periods"]["warmup_days"] = 2
    index = pd.date_range("2022-12-30 01:00", "2024-03-16 00:00", freq="h", tz="UTC")
    prices = pd.Series(1600 + 5 * np.sin(np.arange(len(index)) / 65), index=index)
    bars = pd.DataFrame({"high": prices + 1, "low": prices - 1, "close": prices})
    first, end = pd.Timestamp("2023-01-01").date(), pd.Timestamp("2024-04-30").date()
    monkeypatch.setattr(runner, "performance_periods", lambda cfg: [("All years", first, end)])
    loads = []

    def load(symbol, start, end, **kwargs):
        loads.append(start)
        px = prices[prices.index > pd.Timestamp(start, tz="UTC")]
        return {"prices": px, "bars_15m": bars.loc[px.index]}

    monkeypatch.setattr(pipeline, "load_period_data", load)
    result = runner.start_date_sensitivity(cfg, baseline)
    assert len(loads) == 1
    assert result["through"] == index[-1].isoformat()
    # April has too little observed history, even though the requested end is April 30.
    assert [r["start"] for r in result["rows"]] == ["2023-01", "2023-02", "2023-03"]
    for row in result["rows"]:
        name = row["start"]
        periods = [(name, pd.Timestamp(name).date(), end)]
        if baseline:
            frame = runner.run_baseline(baseline, cfg, periods)[name]
        else:
            frame = runner.run_config_periods(cfg, periods)[name]
        assert frame.equity.iloc[0] == 1000 and frame.position.iloc[0] == 0
        assert row["pnl"] == pytest.approx(frame.equity.iloc[-1] - 1000)
        assert row["minimum"] == pytest.approx(frame.equity.min())


def test_start_report_short_history_and_flat_account(tmp_path):
    path = tmp_path / "start.html"
    args = dict(periods={}, out_path=path, title="Test", initial_capital=1000)
    html = runner.report_robustness(**args, starts={"rows": []}).read_text(encoding="utf-8")
    assert "Requires 12 months" in html
    row = dict(start="2023-01", pnl=0., dd=0., dollars=0., minimum=1000., sharpe=None, survived=True)
    starts = dict(rows=[row], through="2023-12-31T22:00:00Z", capital=1000, holdouts=True, leveraged=True)
    html = runner.report_robustness(**args, starts=starts).read_text(encoding="utf-8")
    assert "Start date sensitivity" in html and "Includes holdouts" in html
    data = html.split("data-starts='", 1)[1].split("'", 1)[0]
    assert json.loads(unescape(data)) == [row]
    assert "Profitable starts</dt><dd>0.0%" in html


def test_all_years_carries_equity_and_position_across_blocks(monkeypatch):
    cfg = validate_config_file(config.CONFIG_PATH)
    history, *blocks = config.performance_periods(cfg)
    assert history == ("All years", min(p[1] for p in blocks), max(p[2] for p in blocks))
    assert blocks == runner.build_periods(cfg)
    assert [p[0] for p in tuning_periods(cfg)] == ["2020-2022", "2023-2025"]

    import quantlab.pipeline as pipeline

    # A midnight close belongs to the previous day's file. Warm-up may include it.
    index = pd.date_range("2022-12-31 23:45", periods=7, freq="5min", tz="UTC")
    prices = pd.Series(np.arange(100., 107.), index=index)
    loads = []

    def load(*args, **kwargs):
        loads.append(args)
        return {"prices": prices, "bars_15m": prices.iloc[::3].to_frame("close")}

    monkeypatch.setattr(pipeline, "load_period_data", load)
    day = index[0].date()
    next_day = index[-1].date()
    periods = [("All years", day, next_day), ("first", day, day), ("second", next_day, next_day)]
    strategy = runner.baseline_strategy("buy_and_hold")
    prepared = runner.prepare_periods(cfg, periods, strategy=strategy, warmup_days=0)
    assert len(loads) == 1
    assert prepared[1].prices.index[-1] == index[3]
    assert prepared[2].prices.index[0] == index[4]
    assert prepared[2].context["bars_15m"].index[0] == index[6]
    frames = runner.run_baseline("buy_and_hold", cfg, prepared=prepared)
    all_years = frames["All years"]
    assert all_years.position.iloc[4] > 0 and frames["second"].position.iloc[0] == 0
    assert all_years.equity.iloc[4] > frames["second"].equity.iloc[0] == 1000
    assert all_years.equity.iloc[-1] == pytest.approx(1050)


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
