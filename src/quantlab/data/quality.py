"""Checks on the actual OHLC inputs, once per load, before any candidate is run."""

from __future__ import annotations

import datetime as dt
import warnings

import numpy as np
import pandas as pd


def check_bars(bars: pd.DataFrame, symbol: str, minutes: int, start: dt.date, end: dt.date) -> None:
    """Reject malformed bars. A midnight close belongs to the preceding UTC file."""
    label = f"{symbol} {minutes}m"
    t = bars.index
    step = pd.Timedelta(minutes=minutes)
    if bars.empty or t.hasnans:
        raise ValueError(f"{label}: empty data or missing timestamps for {start}..{end}")
    if not t.is_unique:
        raise ValueError(f"{label}: duplicate timestamp {t[t.duplicated()][0]}")
    if not t.is_monotonic_increasing:
        raise ValueError(f"{label}: timestamps out of order")
    off_grid = t != t.floor(step)
    if off_grid.any():
        raise ValueError(f"{label}: off-grid close at {t[off_grid][0]}")
    if t[0] <= pd.Timestamp(start, tz="UTC") or t[-1] > pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1):
        raise ValueError(f"{label}: closes {t[0]}..{t[-1]} outside requested days {start}..{end}")

    values = bars[["open", "high", "low", "close"]].to_numpy(dtype=float)
    opening, high, low, close = values.T
    valid = (
        np.isfinite(values).all(axis=1)
        & (low > 0)
        & (low <= np.minimum(opening, close))
        & (np.maximum(opening, close) <= high)
    )
    if not valid.all():
        raise ValueError(f"{label}: invalid OHLC at {t[~valid][0]}")


def warn_on_gaps(index: pd.DatetimeIndex, symbol: str, start: dt.date, end: dt.date) -> None:
    """Flag possible gaps without assuming every weekday is a trading day."""
    step = pd.Timedelta(minutes=5)
    opens = index - step
    days = opens.normalize().unique()
    absent = pd.bdate_range(start, end, tz="UTC").difference(days)
    if len(absent):
        sample = ", ".join(absent[:8].strftime("%Y-%m-%d"))
        warnings.warn(
            f"{symbol} 5m: requested {start}..{end}, observed {days[0].date()}..{days[-1].date()}. "
            f"{len(absent)} weekdays without bars (may include holidays): {sample}",
            stacklevel=2,
        )

    # Treat a gap across the New York daily break or weekend as a session boundary.
    # Use local wall time so the boundary follows daylight saving.
    local = opens.tz_convert("America/New_York").tz_localize(None)
    session = (local - pd.Timedelta(hours=18)).normalize()
    gaps = (index[1:] - index[:-1] > step) & (session[1:] == session[:-1])
    if gaps.any():
        missing = index[:-1][gaps] + step
        sample = ", ".join(missing[:8].strftime("%Y-%m-%d %H:%M"))
        warnings.warn(
            f"{symbol} 5m: intraday gaps ({len(missing)}), first missing closes (UTC): {sample}",
            stacklevel=2,
        )


def check_alignment(bars_5m: pd.DataFrame, bars_15m: pd.DataFrame, symbol: str) -> None:
    """Rebuild the 15m OHLC from close-stamped 5m bars, including partial sessions."""
    expected = bars_5m.resample("15min", closed="right", label="right").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}
    ).dropna()
    different = expected.index.symmetric_difference(bars_15m.index)
    if len(different):
        raise ValueError(f"{symbol}: 5m/15m timestamp mismatch at {different[0]}")
    match = np.isclose(expected.to_numpy(), bars_15m[expected.columns].to_numpy(), rtol=1e-10, atol=1e-12)
    if not match.all():
        raise ValueError(f"{symbol}: 5m/15m OHLC mismatch at {expected.index[~match.all(axis=1)][0]}")
