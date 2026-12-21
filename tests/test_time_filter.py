"""time_filter: blocked months + event windows from the calendar; fails loudly, never silently."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import pytest

from quantlab.paths import EVENT_CALENDAR
from quantlab.pipeline import decision_allow_mask, load_time_filter_mask
from quantlab.time_filter.core import new_york_to_utc

DAY = dt.date(2024, 7, 31)
FOMC_2H = {"FOMC": {"pre_hours": 2.0, "post_hours": 0.5}}


def _calendar(tmp_path: Path, rows: list[tuple[str, str, str]], unscheduled: tuple[str, ...] = ()) -> Path:
    """Calendar file in the real format: date, time_et (New York), event, scheduled, note."""
    p = tmp_path / "events.csv"
    rows = [(*r, "no" if r[0] in unscheduled else "yes", "") for r in rows]
    pd.DataFrame(rows, columns=["date", "time_et", "event", "scheduled", "note"]).to_csv(p, index=False)
    return p


def _mask(events: dict | None, calendar: Path, idx: pd.DatetimeIndex, start=DAY, end=DAY, months=None):
    tf = {k: v for k, v in (("events", events), ("months", months)) if v}
    return load_time_filter_mask(idx, start, end, cfg={"time_filter": tf} if tf else {}, calendar=calendar)


SUMMER_FOMC = [("2024-06-12", "14:00", "FOMC"), ("2024-07-31", "14:00", "FOMC"), ("2024-09-18", "14:00", "FOMC")]


def test_event_window_uses_new_york_time(tmp_path: Path) -> None:
    # 14:00 New York in July is 18:00 UTC, so 2h before / 30min after blocks 16:00-18:30 UTC.
    idx = pd.date_range("2024-07-31 15:50", "2024-07-31 18:40", freq="5min", tz="UTC")
    m = _mask(FOMC_2H, _calendar(tmp_path, SUMMER_FOMC), idx)
    blocked = idx[~m.to_numpy()]
    assert blocked[0] == pd.Timestamp("2024-07-31 16:00", tz="UTC")
    assert blocked[-1] == pd.Timestamp("2024-07-31 18:30", tz="UTC")


def test_only_configured_event_types_are_blocked(tmp_path: Path) -> None:
    cal = _calendar(tmp_path, [*SUMMER_FOMC, ("2024-07-31", "08:30", "CPI")])
    idx = pd.date_range("2024-07-31 12:00", "2024-07-31 13:00", freq="5min", tz="UTC")
    assert _mask(FOMC_2H, cal, idx).all()  # CPI is in the file but not configured


def test_months_block_without_events(tmp_path: Path) -> None:
    # Bars are stamped at their close: the 1 June 00:00 bar is May's last 5 minutes, 1 July 00:00 is June's.
    idx = pd.DatetimeIndex(["2026-05-31 23:55", "2026-06-01 00:00", "2026-06-01 00:05", "2026-06-30 23:55",
                            "2026-07-01 00:00", "2026-07-01 00:05"], tz="UTC")
    m = _mask(None, tmp_path / "unused.csv", idx, dt.date(2026, 5, 31), dt.date(2026, 7, 1), months={"block": [6]})
    assert m.tolist() == [True, True, False, False, False, True]


def test_no_time_filter_means_no_mask(tmp_path: Path) -> None:
    idx = pd.date_range("2024-07-31", periods=3, freq="5min", tz="UTC")
    assert _mask(None, tmp_path / "unused.csv", idx) is None


def test_missing_calendar_file_raises(tmp_path: Path) -> None:
    idx = pd.date_range("2024-07-31", periods=3, freq="5min", tz="UTC")
    with pytest.raises(FileNotFoundError):
        _mask(FOMC_2H, tmp_path / "nope.csv", idx)


def test_unknown_event_type_raises(tmp_path: Path) -> None:
    idx = pd.date_range("2024-07-31", periods=3, freq="5min", tz="UTC")
    with pytest.raises(ValueError, match="'CPI'"):
        _mask({"CPI": {"pre_hours": 1.0}}, _calendar(tmp_path, SUMMER_FOMC), idx)


def test_calendar_not_covering_the_period_raises(tmp_path: Path) -> None:
    # Like the old FOMC file, which started in 2021 and silently left 2020 unfiltered.
    cal = _calendar(tmp_path, [("2021-01-27", "14:00", "FOMC"), ("2021-03-17", "14:00", "FOMC")])
    idx = pd.date_range("2020-01-02", periods=3, freq="5min", tz="UTC")
    with pytest.raises(ValueError, match="doesn't cover"):
        _mask(FOMC_2H, cal, idx, dt.date(2020, 1, 1), dt.date(2020, 12, 31))


def test_new_york_to_utc_handles_daylight_saving() -> None:
    assert new_york_to_utc("2024-07-31", "14:00") == pd.Timestamp("2024-07-31 18:00", tz="UTC")  # EDT
    assert new_york_to_utc("2024-12-18", "14:00") == pd.Timestamp("2024-12-18 19:00", tz="UTC")  # EST


def test_real_calendar_has_every_fomc_statement_dec_2017_to_2026() -> None:
    df = pd.read_csv(EVENT_CALENDAR, dtype=str)
    fomc = df[df["event"] == "FOMC"]
    per_year = fomc["date"].str[:4].value_counts().sort_index().to_dict()
    assert per_year == {
        "2017": 1, "2018": 8, "2019": 9, "2020": 10, "2021": 8, "2022": 8, "2023": 8, "2024": 8, "2025": 8, "2026": 8
    }
    assert fomc["date"].min() == "2017-12-13"  # the 2018 period's warm-up starts 2017-12-11
    # Missing from the old calendar: three 2023-24 meetings and the 2020 emergency actions.
    assert {"2023-02-01", "2023-11-01", "2024-05-01", "2020-03-03", "2020-03-15", "2020-03-23"} <= set(fomc["date"])
    assert set(fomc.loc[fomc["scheduled"] == "no", "date"]) == {"2019-10-11", "2020-03-03", "2020-03-15", "2020-03-23"}


def _blocked_decisions(calendar: Path, idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    cfg = {"time_filter": {"events": FOMC_2H}}
    allow = decision_allow_mask(idx, idx[0].date(), idx[-1].date(), cfg=cfg, lag=1, calendar=calendar)
    return idx[~allow.to_numpy()]


def test_an_unscheduled_event_only_blocks_decisions_made_after_it(tmp_path: Path) -> None:
    # Released 10:00 New York = 14:00 UTC, flat for 30 minutes after. A decision fills one bar later.
    rows = [*SUMMER_FOMC[::2], ("2024-07-31", "10:00", "FOMC")]
    idx = pd.date_range("2024-07-31 10:00", "2024-07-31 18:00", freq="5min", tz="UTC")
    surprise = _blocked_decisions(_calendar(tmp_path, rows, unscheduled=("2024-07-31",)), idx)
    assert list(surprise) == list(pd.date_range("2024-07-31 14:05", "2024-07-31 14:20", freq="5min", tz="UTC"))
    # The same release announced beforehand: out before the 2h window opens at 12:00.
    scheduled = _blocked_decisions(_calendar(tmp_path, rows), idx)
    assert scheduled[0] == pd.Timestamp("2024-07-31 11:50", tz="UTC") and scheduled[-1] == surprise[-1]


def test_an_unscheduled_weekend_event_blocks_nothing_on_friday(tmp_path: Path) -> None:
    # Like 15 March 2020: released on a Sunday, between Friday's last bar and Sunday's first.
    rows = [*SUMMER_FOMC[::2], ("2024-07-28", "17:00", "FOMC")]
    idx = pd.date_range("2024-07-26 19:00", "2024-07-26 21:00", freq="5min", tz="UTC").append(
        pd.date_range("2024-07-28 22:05", "2024-07-29 02:00", freq="5min", tz="UTC"))
    assert len(_blocked_decisions(_calendar(tmp_path, rows, unscheduled=("2024-07-28",)), idx)) == 0
    assert len(_blocked_decisions(_calendar(tmp_path, rows), idx)) > 0


def test_decisions_dont_depend_on_the_timestamp_unit(tmp_path: Path) -> None:
    # The data ends just before the window, so the bar size decides what the last decisions may hold.
    cal = _calendar(tmp_path, SUMMER_FOMC)
    idx = pd.date_range("2024-07-31 14:00", "2024-07-31 15:55", freq="5min", tz="UTC")
    blocked = {unit: list(_blocked_decisions(cal, idx.as_unit(unit))) for unit in ("ns", "us", "s")}
    assert blocked["ns"] == [pd.Timestamp("2024-07-31 15:50", tz="UTC"), pd.Timestamp("2024-07-31 15:55", tz="UTC")]
    assert blocked["us"] == blocked["s"] == blocked["ns"]


def test_a_calendar_row_must_say_whether_it_was_scheduled(tmp_path: Path) -> None:
    cal = _calendar(tmp_path, SUMMER_FOMC)
    cal.write_text(cal.read_text(encoding="utf-8").replace("2024-07-31,14:00,FOMC,yes", "2024-07-31,14:00,FOMC,"), encoding="utf-8")
    with pytest.raises(ValueError, match="scheduled.*2024-07-31"):
        _blocked_decisions(cal, pd.date_range("2024-07-31", periods=3, freq="5min", tz="UTC"))
