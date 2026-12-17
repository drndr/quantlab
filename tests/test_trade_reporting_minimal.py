from __future__ import annotations

import html
from pathlib import Path

import pandas as pd

from quantlab.engine.trades import build_trade_ledger, duration_bin
from quantlab.reporting.generate_trades_report import report_periods_trades_html


def _toy_bt_two_trades() -> pd.DataFrame:
    # 12 bars of 5min. Two trades: long for 3 bars, flat, short for 2 bars.
    idx = pd.date_range("2025-01-01", periods=12, freq="5min")

    position = [0, 1, 1, 1, 0, 0, -1, -1, 0, 0, 0, 0]

    # Keep return math simple (small returns during in-position bars).
    returns_net = [0.0] * 12
    returns_net[1:4] = [0.001, 0.001, -0.0005]  # trade 1
    returns_net[6:8] = [-0.001, 0.002]  # trade 2

    equity = [1000.0]
    for r in returns_net[1:]:
        equity.append(equity[-1] * (1.0 + r))

    costs = [0.0] * 12
    costs[1] = 0.2
    costs[6] = 0.2

    return pd.DataFrame(
        {
            "position": position,
            "returns_net": returns_net,
            "equity": equity,
            "costs": costs,
        },
        index=idx,
    )


def test_ledger_columns_and_sides_with_and_without_a_timezone() -> None:
    bt = _toy_bt_two_trades()
    for frame in (bt, bt.tz_localize("UTC")):
        ledger = build_trade_ledger(frame)
        assert ledger["side"].tolist() == ["long", "short"]
        assert {
            "trade_id", "entry_time", "exit_time", "bars", "entry_equity", "exit_equity",
            "pnl_net", "trade_return", "costs_total", "win", "open",
        } <= set(ledger.columns)


def test_report_periods_trades_html_no_trades(tmp_path: Path) -> None:
    idx = pd.date_range("2025-01-01", periods=10, freq="5min")
    bt = pd.DataFrame({"position": 0.0, "returns_net": 0.0, "equity": 1000.0}, index=idx)

    out = report_periods_trades_html(periods={"P": bt}, out_path=tmp_path / "r.html", title="X")
    html = out.read_text(encoding="utf-8")
    assert "No trades" in html


def test_report_periods_trades_html_smoke(tmp_path: Path) -> None:
    bt = _toy_bt_two_trades()
    out = report_periods_trades_html(periods={"P": bt}, out_path=tmp_path / "r2.html", title="Toy")
    html = out.read_text(encoding="utf-8")
    assert "Toy" in html
    assert "<table" in html and 'class="histogram"' in html
    # Both toy trades are profitable. Neither belongs in a second ranking as a loss.
    assert "Largest gains" in html and "No losing trades" in html


def test_costs_total_includes_the_overnight_swap() -> None:
    bt = _toy_bt_two_trades()
    bt["swap"] = 0.0
    bt.iloc[3, bt.columns.get_loc("swap")] = 0.5  # while the first trade is held
    bt.iloc[8, bt.columns.get_loc("swap")] = 0.25  # on the second trade's exit bar
    assert build_trade_ledger(bt)["costs_total"].round(9).tolist() == [0.7, 0.45]


def test_month_and_duration_tables_leave_out_the_holdout(tmp_path: Path) -> None:
    tuning = _toy_bt_two_trades()  # January, trades of 3 and 2 bars
    long_trade = pd.DataFrame(
        {"position": [0.0] + [1.0] * 400 + [0.0], "returns_net": 0.0, "equity": 1000.0, "costs": 0.0},
        index=pd.date_range("2026-03-02", periods=402, freq="5min"),
    )
    periods = {"2025": tuning, "2026": long_trade}
    bins = {n: str(duration_bin(build_trade_ledger(bt)["bars"])[0]) for n, bt in periods.items()}
    assert bins["2025"] != bins["2026"]

    def cells(exclude: list[str]) -> str:
        return report_periods_trades_html(
            periods=periods, out_path=tmp_path / "t.html", score_exclude=exclude
        ).read_text(encoding="utf-8")

    full, filtered = cells([]), cells(["2026"])
    for holdout_cell in ("<td>Mar</td>", f"<td>{html.escape(bins['2026'])}</td>"):
        assert holdout_cell in full
        assert holdout_cell not in filtered
    assert "<td>Jan</td>" in filtered and "<td>2026</td>" in filtered  # its own row stays
