"""The costs a run is charged are spelled out on the webapp's start page and in each report."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest

from quantlab.pipeline import cost_lines
from quantlab.reporting.generate_equity_report import report_periods_equity_only
from quantlab.strategies import BacktestConfig
from quantlab.webui.templates import render_index

IC = BacktestConfig(fee_per_lot=3.5, spread_per_lot=4.0, swap_long_over_fed_funds=1.1)


def test_rows_spell_out_commission_spread_and_swap() -> None:
    rows = {label: (value, detail) for label, value, detail in cost_lines(IC)}
    assert rows["Commission"] == ("$7.00 per lot", "round turn ($3.50 per side)")
    assert rows["Spread"][0] == "$0.08/oz" and "no extra slippage" in rows["Spread"][1]
    assert rows["Overnight swap"][0] == "fed funds + 1.10%/yr"
    assert dict((l, v) for l, v, _ in cost_lines(replace(IC, swap_long_over_fed_funds=None)))["Overnight swap"] == "off"


def test_report_header_shows_the_costs(tmp_path: Path) -> None:
    idx = pd.date_range("2025-01-01", periods=24 * 12 * 3, freq="5min", tz="UTC")
    bt = pd.DataFrame({"equity": 1000.0, "returns_net": 0.0, "position": 0.0, "costs": 0.0}, index=idx)
    out = report_periods_equity_only(
        periods={"P": bt}, out_path=tmp_path / "eq.html", title="T", initial_capital=1000.0, costs=cost_lines(IC)
    )
    page = out.read_text(encoding="utf-8")
    assert "<b>fed funds + 1.10%/yr</b>" in page and ".costs-row" in page  # the block and its styles


def test_start_page_shows_the_configured_costs() -> None:
    page = render_index()
    assert "<b>$7.00 per lot</b>" in page and "<b>$0.08/oz</b>" in page and "<b>fed funds + 1.10%/yr</b>" in page
    assert "Baselines" not in page


def test_buy_and_hold_is_gold_price_without_costs() -> None:
    from quantlab.webui.runner import _buy_and_hold_config

    bh = _buy_and_hold_config(pd.Series([2000.0, 2010.0]), IC)
    assert (bh.fee_per_lot, bh.spread_per_lot, bh.swap_long_over_fed_funds) == (0.0, 0.0, None)
    assert bh.leverage is None and bh.lot_per_size == pytest.approx(1000.0 / (2000.0 * 100.0))
