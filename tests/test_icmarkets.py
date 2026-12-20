"""Exercise the downloader without a terminal or a network connection."""

import datetime as dt
import sys
from types import SimpleNamespace

import numpy as np
import polars as pl
import pytest

from quantlab.data import download, icmarkets


@pytest.fixture
def mt(tmp_path, monkeypatch):
    terminal = SimpleNamespace(
        initialize=lambda: True, shutdown=lambda: None, COPY_TICKS_ALL=-1,
        terminal_info=lambda: SimpleNamespace(connected=True),
        account_info=lambda: SimpleNamespace(server="ICMarketsEU-Demo"),
        symbol_info=lambda symbol: True,
    )
    monkeypatch.setitem(sys.modules, "MetaTrader5", terminal)
    monkeypatch.setattr(download, "DATA", tmp_path)
    return terminal


def test_server_clock_tracks_us_dst(mt):
    # Europe has switched back by Oct 28, New York has not.
    day = dt.date(2026, 10, 28)
    assert icmarkets._boundary(day).hour == 3
    assert icmarkets._boundary(dt.date(2026, 11, 2)).hour == 2
    server_ms = int(dt.datetime(2026, 10, 28, 3, tzinfo=dt.UTC).timestamp()) * 1000
    ticks = np.array([(server_ms, 100, 102)], dtype=[("time_msc", "i8"), ("bid", "f8"), ("ask", "f8")])
    mt.copy_ticks_range = lambda *args: ticks
    assert icmarkets._quotes(mt, "XAUUSD", day)["ts"][0] == dt.datetime(2026, 10, 28, tzinfo=dt.UTC)


def test_disconnect_reports_unattempted_days(mt, monkeypatch, capsys):
    connected = iter([True, False])
    mt.terminal_info = lambda: SimpleNamespace(connected=next(connected))
    monkeypatch.setattr(icmarkets, "_quotes", lambda *args: pl.DataFrame())
    assert download.main(["--source", "icmarkets", "--start", "2025-07-01", "--end", "2025-07-03"]) == 1
    errors = capsys.readouterr().err
    assert "2025-07-01: connect MT5" in errors
    assert "2025-07-02: not attempted" in errors
    assert "2025-07-03: not attempted" in errors


def test_tick_archive_and_midpoint_bars(mt, tmp_path):
    midnight = dt.datetime(2025, 7, 1, tzinfo=dt.UTC)
    start = int(midnight.timestamp() + 3 * 3600) * 1000
    ticks = np.array(
        [(start, 100, 102), (start, 102, 104), (start + 300_000, 98, 100),
         (start + 86_400_000, 900, 902)],
        dtype=[("time_msc", "i8"), ("bid", "f8"), ("ask", "f8")],
    )
    mt.copy_ticks_range = lambda *args: ticks
    args = ["--source", "icmarkets", "--start", "2025-07-01", "--end", "2025-07-01"]
    assert download.main(args) == 0
    rel = "ICMarketsEU-Demo/XAUUSD/2025/2025-07-01.parquet"
    raw = pl.read_parquet(tmp_path / "icmarkets_ticks" / rel)
    assert raw["ts"].to_list() == [midnight, midnight, midnight + dt.timedelta(minutes=5)]
    bars = pl.read_parquet(tmp_path / "icmarkets_5m_ohlc" / rel)
    assert bars.row(0) == (midnight + dt.timedelta(minutes=5), 101, 103, 101, 103)

    # Rebuild from the archive and protect it if history rolls off.
    mt.copy_ticks_range = lambda *args: ticks[:1]
    assert download.main(args + ["--out-15m-ohlc", str(tmp_path / "rebuilt")]) == 0
    assert pl.read_parquet(tmp_path / "rebuilt" / rel).row(0) == (
        midnight + dt.timedelta(minutes=15), 101, 103, 99, 99
    )
    assert download.main(args + ["--overwrite"]) == 1
    assert pl.read_parquet(tmp_path / "icmarkets_ticks" / rel).equals(raw)
