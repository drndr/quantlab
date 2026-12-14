"""Overnight financing (swap) for long positions held through the daily rollover.

The broker charges a long position at each weekday's rollover, 17:00 New York time:

    price x (fed funds rate + over_fed_funds) / 100 / 360   USD per oz per night

Wednesday's rollover charges three nights (it covers the weekend). The rate comes from
data/rates/fed_funds.csv (FRED series DFF, % a year), so the charge follows the Fed:
near zero in 2020-21, about 5% a year in 2023-24.
"""

from __future__ import annotations

import datetime as dt
import warnings
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

NEW_YORK = ZoneInfo("America/New_York")
ROLLOVER = dt.time(17, 0)  # New York
TRIPLE_DAY = 2  # Wednesday (Monday = 0)
STALE_AFTER = dt.timedelta(days=14)  # warn when the rates file ends this long before a rollover


def load_fed_funds(path: str | Path) -> pd.Series:
    """Daily fed funds rate (% a year) by date, from FRED's DFF CSV (observation_date, DFF)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Rates file not found: {path} (see data/rates/README.md)")
    df = pd.read_csv(path)
    rates = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").to_numpy(), index=pd.to_datetime(df.iloc[:, 0]))
    return rates.dropna().sort_index()


def long_swap_per_oz(prices: pd.Series, *, over_fed_funds: float, rates: pd.Series) -> pd.Series:
    """USD per oz held long through each rollover, on the first bar after it (0 on other bars).

    Bars are stamped with their close time, so a rollover at R falls between bar t-1 (close <= R)
    and bar t (close > R): the engine charges what was held going into bar t, priced at bar t-1.
    Several rollovers inside one gap (a holiday) add up.
    """
    idx = pd.DatetimeIndex(prices.index)
    out = np.zeros(len(idx))
    if len(idx) < 2:
        return pd.Series(out, index=idx)

    first, last = idx[0].tz_convert(NEW_YORK).date(), idx[-1].tz_convert(NEW_YORK).date()
    days = [d.date() for d in pd.date_range(first, last, freq="B")]  # weekdays
    rolls = pd.DatetimeIndex([pd.Timestamp(dt.datetime.combine(d, ROLLOVER), tz=NEW_YORK) for d in days]).tz_convert("UTC")
    keep = (rolls >= idx[0]) & (rolls < idx[-1])
    days = [d for d, k in zip(days, keep) if k]
    rolls = rolls[keep]
    if not len(rolls):
        return pd.Series(out, index=idx)

    if pd.Timestamp(days[0]) < rates.index[0]:
        raise ValueError(f"Rates file starts {rates.index[0]:%Y-%m-%d}, after the first rollover {days[0]}")
    if pd.Timestamp(days[-1]) - rates.index[-1] > STALE_AFTER:
        warnings.warn(
            f"Rates file ends {rates.index[-1]:%Y-%m-%d}; using that rate up to {days[-1]} "
            "(update it: see data/rates/README.md)",
            stacklevel=2,
        )

    rate = rates.reindex(pd.DatetimeIndex([pd.Timestamp(d) for d in days]), method="ffill").to_numpy()
    nights = np.array([3 if d.weekday() == TRIPLE_DAY else 1 for d in days])
    t = idx.searchsorted(rolls, side="right")  # first bar closing after the rollover
    price = prices.to_numpy(dtype=float)[t - 1]
    np.add.at(out, t, price * (rate + over_fed_funds) / 100.0 / 360.0 * nights)
    return pd.Series(out, index=idx, name="swap_per_oz")
