"""Overnight swap: charged on longs held through the 17:00 New York rollover, triple on Wednesday."""

from __future__ import annotations

import pandas as pd
import pytest

from quantlab.engine.backtest import backtest_positions_account_margin
from quantlab.engine.swap import load_fed_funds, long_swap_per_oz
from quantlab.paths import FED_FUNDS

# One trading week of 5-minute bars, Monday 3 June 2024 to Friday 7 June (New York summer time).
IDX = pd.date_range("2024-06-02 22:05", "2024-06-07 21:00", freq="5min", tz="UTC")
PRICE = pd.Series(2000.0, index=IDX)
RATES = pd.Series(4.0, index=pd.date_range("2024-05-01", "2024-06-30"))  # % a year
NIGHT = 2000.0 * (4.0 + 1.1) / 100 / 360  # USD per oz per night


def _swap(prices: pd.Series = PRICE, rates: pd.Series = RATES) -> pd.Series:
    return long_swap_per_oz(prices, over_fed_funds=1.1, rates=rates)


def test_charged_after_each_weekday_rollover_three_nights_on_wednesday() -> None:
    s = _swap()
    charged = s[s > 0]
    # 17:00 New York is 21:00 UTC in June: the charge lands on the first bar closing after it.
    assert list(charged.index) == [pd.Timestamp(f"2024-06-0{d} 21:05", tz="UTC") for d in (3, 4, 5, 6)]
    assert charged.tolist() == pytest.approx([NIGHT, NIGHT, 3 * NIGHT, NIGHT])  # Friday's falls after the last bar


def test_engine_charges_what_was_held_going_into_the_rollover() -> None:
    swap = _swap()
    held = pd.Series(2.0, index=IDX)  # 2 oz all week
    flat_before = held.where(IDX < pd.Timestamp("2024-06-04 21:05", tz="UTC"), 0.0)  # exits Tuesday at the rollover bar
    enters_after = held.where(IDX >= pd.Timestamp("2024-06-05 21:05", tz="UTC"), 0.0)  # enters after Wednesday's

    def run(pos: pd.Series, **kw) -> pd.DataFrame:
        return backtest_positions_account_margin(prices=PRICE, positions_size=pos, lag=0, use_numba=False, **kw)

    assert run(held, swap_per_unit=swap)["swap"].sum() == pytest.approx(2 * 6 * NIGHT)
    assert run(held, swap_per_unit=swap)["equity"].iloc[-1] == pytest.approx(1000.0 - 2 * 6 * NIGHT)
    assert run(flat_before, swap_per_unit=swap)["swap"].sum() == pytest.approx(2 * 2 * NIGHT)  # Mon + Tue
    assert run(enters_after, swap_per_unit=swap)["swap"].sum() == pytest.approx(2 * NIGHT)  # Thu only
    assert run(held)["equity"].iloc[-1] == 1000.0  # no swap given: none charged


def test_swap_needs_long_positions() -> None:
    with pytest.raises(ValueError, match="long positions only"):
        backtest_positions_account_margin(prices=PRICE, positions_size=pd.Series(-1.0, index=IDX), swap_per_unit=_swap())


def test_rates_must_cover_the_start_and_warn_when_stale() -> None:
    with pytest.raises(ValueError, match="Rates file starts"):
        _swap(rates=RATES["2024-06-05":])
    with pytest.warns(UserWarning, match="Rates file ends 2024-05-20"):
        _swap(rates=RATES[:"2024-05-20"])


def test_real_rates_file() -> None:
    rates = load_fed_funds(FED_FUNDS)
    assert rates.index[0] <= pd.Timestamp("2018-12-11")  # covers the 2019 warm-up
    assert rates["2021"].max() < 0.2 and rates["2023-08":"2024-08"].min() > 5.0  # zero-rate years vs 2023-24


@pytest.mark.parametrize(
    ("costs", "expected"),
    [
        ({"swap": {"enabled": True, "long_over_fed_funds": 1.1}}, 1.1),
        ({"swap": {"long_over_fed_funds": 1.1}}, 1.1),  # enabled by default
        ({"swap": {"enabled": False, "long_over_fed_funds": 1.1}}, None),
        ({}, None),
    ],
    ids=["on", "on-by-default", "off", "no-block"],
)
def test_config_switch(costs: dict, expected: float | None) -> None:
    from quantlab.configs.schema import validate_config_dict
    from quantlab.pipeline import backtest_config

    cfg = validate_config_dict({"periods": {"mode": "yearly"}, "costs": costs, "pipeline": [{"gate": "time_filter", "params": {}}]})
    assert backtest_config(cfg).swap_long_over_fed_funds == expected


def test_config_rejects_the_old_flat_key() -> None:
    from pydantic import ValidationError

    from quantlab.configs.schema import validate_config_dict

    with pytest.raises(ValidationError):
        validate_config_dict({"periods": {"mode": "yearly"}, "costs": {"swap_long_over_fed_funds": 1.1}})
