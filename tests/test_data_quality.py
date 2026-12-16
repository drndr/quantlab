"""Backtest input checks using small, local OHLC fixtures."""

import datetime as dt
import warnings

import numpy as np
import pandas as pd
import pytest

from quantlab import pipeline
from quantlab.data.quality import check_alignment, check_bars, warn_on_gaps

DAY = dt.date(2024, 7, 31)


def _bars():
    t = pd.date_range("2024-07-31 13:05", periods=3, freq="5min", tz="UTC")
    return pd.DataFrame({"open": 100., "high": 102., "low": 99., "close": [100., 101., 102.]}, index=t)


def _write(root, bars):
    dest = root / "XAUUSD" / "2024"
    dest.mkdir(parents=True)
    bars.rename_axis("ts").reset_index().to_parquet(dest / f"{DAY}.parquet")


@pytest.mark.parametrize("column,value", [
    ("low", 101.), ("high", 99.), ("open", np.nan), ("close", np.inf), ("low", 0.),
])
def test_invalid_ohlc_rejected(column, value):
    bars = _bars()
    bars.loc[bars.index[0], column] = value
    with pytest.raises(ValueError, match="invalid OHLC.*13:05"):
        check_bars(bars, "XAUUSD", 5, DAY, DAY)


def test_timestamps_and_midnight_close():
    bars = _bars()
    with pytest.raises(ValueError, match="duplicate timestamp"):
        check_bars(pd.concat([bars, bars]), "XAUUSD", 5, DAY, DAY)
    with pytest.raises(ValueError, match="off-grid"):
        check_bars(bars.shift(freq="1min"), "XAUUSD", 5, DAY, DAY)
    with pytest.raises(ValueError, match="outside requested"):
        check_bars(bars.shift(freq="1D"), "XAUUSD", 5, DAY, DAY)
    check_bars(bars.shift(freq="10h45min"), "XAUUSD", 5, DAY, DAY)


def test_gap_checks_report_dates_and_skip_session_breaks():
    with pytest.warns(UserWarning, match="intraday gaps.*13:10"):
        warn_on_gaps(_bars().index.delete(1), "XAUUSD", DAY, DAY)
    with pytest.warns(UserWarning, match="weekdays without bars.*2024-08-01"):
        warn_on_gaps(_bars().index, "XAUUSD", DAY, DAY + dt.timedelta(days=1))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        # Summer New York rollover, then Friday close and Sunday open.
        index = pd.to_datetime(["2024-08-01 21:00", "2024-08-01 22:05"], utc=True)
        warn_on_gaps(index, "XAUUSD", index[0].date(), index[-1].date())
        index = pd.to_datetime(["2024-08-02 21:00", "2024-08-04 22:05"], utc=True)
        warn_on_gaps(index, "XAUUSD", index[0].date(), index[-1].date())


def test_timeframe_alignment_includes_high_low_and_timestamps():
    bars = _bars()
    check_alignment(bars, bars.tail(1), "XAUUSD")
    with pytest.raises(ValueError, match="OHLC mismatch"):
        check_alignment(bars, bars.tail(1).assign(high=103.), "XAUUSD")
    with pytest.raises(ValueError, match="timestamp mismatch"):
        check_alignment(bars, bars.tail(1).shift(freq="15min"), "XAUUSD")


def test_config_roots_are_used_and_part_of_the_sweep_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "WORKSPACE", tmp_path)
    bars = _bars()
    _write(tmp_path / "five", bars)
    _write(tmp_path / "fifteen", bars.tail(1))
    _write(tmp_path / "bad", bars.tail(1).assign(high=103.))
    roots = {"root_5m_ohlc": "five", "root_15m_ohlc": str(tmp_path / "fifteen")}
    cfg = {"roots": roots, "pipeline": [{"gate": "ema_sep", "params": {"ema_fast": 5, "ema_slow": 10}}]}
    periods = [("one", DAY, DAY)]
    spec = pipeline.data_spec(cfg, periods)
    (prepared,) = pipeline.prepare_periods(cfg, periods)
    assert prepared.prices.tolist() == [100., 101., 102.]
    assert prepared.context["bars_15m"]["close"].tolist() == [102.]
    roots["root_15m_ohlc"] = "bad"
    assert spec != pipeline.data_spec(cfg, periods)
    with pytest.raises(ValueError, match="OHLC mismatch"):
        pipeline.prepare_periods(cfg, periods)
    roots["root_5m_ohlc"] = "other"
    assert spec.root_5m != pipeline.data_spec(cfg, periods).root_5m


def test_warmup_only_cannot_be_scored(tmp_path):
    _write(tmp_path, _bars())
    cfg = {"roots": {"root_5m_ohlc": str(tmp_path)}, "pipeline": [{"gate": "time_filter"}]}
    tomorrow = DAY + dt.timedelta(days=1)
    with pytest.warns(UserWarning, match="without bars"), pytest.raises(ValueError, match="no XAUUSD bars"):
        pipeline.prepare_periods(cfg, [("empty", tomorrow, tomorrow)], warmup_days=1)
