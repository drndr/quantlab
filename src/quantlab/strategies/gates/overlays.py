from __future__ import annotations

import numpy as np
import pandas as pd

from ...engine.metrics import TRADING_DAY_ROLLOVER_HOUR, TRADING_DAY_TZ
from ...time_filter.core import _parse_hhmm
from .registry import register_gate


@register_gate("fix_bounce")
class FixBounceGate:
    """Long overlay during a scheduled local-clock window (e.g. post-LBMA PM fix bounce).

    Unlike entry filters (which zero out positions), this gate raises flat or smaller
    positions to at least ``size`` during ``[start_hhmm, start_hhmm + duration_minutes)``
    on weekdays in ``tz`` (DST-aware), optionally gated by prior-day realized volatility.

    Timing
    ------
    ``start_hhmm`` is the first **decision** bar close in ``tz``. Under the engine's
    one-bar lag (``lag=1``) on 5m bars, ``start_hhmm="15:00"`` and ``duration_minutes=25``
    sets decisions on 15:00..15:20 London, entering at the 15:05 close and exiting at the
    15:30 close (holding 15:05 -> 15:30 London).

    Volatility filter (causal)
    --------------------------
    When ``min_vol_pct > 0``, daily close-to-close volatility over the preceding
    ``vol_days`` completed New York 17:00 trading days (annualized with sqrt(252), in %)
    must be at least ``min_vol_pct``. Only days strictly before the current trading day
    are used, so the gate uses no intraday or future data.
    """

    data_requirements: dict[str, str] = {}

    def __init__(
        self,
        *,
        start_hhmm: str = "15:00",
        duration_minutes: int = 25,
        tz: str = "Europe/London",
        vol_days: int = 10,
        min_vol_pct: float = 16.0,
        size: float = 1.0,
    ):
        sh, sm = _parse_hhmm(start_hhmm)
        if not (0 <= sh <= 23 and 0 <= sm <= 59):
            raise ValueError(f"Invalid start_hhmm: {start_hhmm!r}")
        if duration_minutes <= 0 or duration_minutes > 24 * 60:
            raise ValueError(f"duration_minutes must be in 1..1440, got {duration_minutes}")
        if vol_days < 2:
            raise ValueError(f"vol_days must be >= 2, got {vol_days}")
        if min_vol_pct < 0.0:
            raise ValueError(f"min_vol_pct must be >= 0, got {min_vol_pct}")
        if size <= 0.0:
            raise ValueError(f"size must be positive, got {size}")

        self.start_hhmm = start_hhmm
        self._start_min = sh * 60 + sm
        self.duration_minutes = int(duration_minutes)
        self.tz = str(tz)
        self.vol_days = int(vol_days)
        self.min_vol_pct = float(min_vol_pct)
        self.size = float(size)

    @property
    def name(self) -> str:
        vol = "" if self.min_vol_pct <= 0 else f", vol{self.vol_days}>={self.min_vol_pct:g}%"
        return f"FixBounce({self.start_hhmm}+{self.duration_minutes}m {self.tz}{vol})"

    def _prior_day_vol(self, prices: pd.Series) -> pd.Series:
        idx = pd.DatetimeIndex(prices.index)
        if idx.tz is None:
            idx = idx.tz_localize("UTC")
        else:
            idx = idx.tz_convert("UTC")
        px = prices.astype(float).copy()
        px.index = idx

        # Group close-stamped bars into NY 17:00 trading days (matches engine/metrics.py & swap.py).
        end = (idx - pd.Timedelta(1, "ns")).tz_convert(TRADING_DAY_TZ).tz_localize(None)
        tday = (end + pd.Timedelta(hours=24 - TRADING_DAY_ROLLOVER_HOUR)).normalize()
        daily_close = px.groupby(tday, sort=True).last()
        vol = (
            daily_close.pct_change()
            .rolling(self.vol_days, min_periods=self.vol_days)
            .std()
            * np.sqrt(252.0)
            * 100.0
        ).shift(1)
        return pd.Series(tday.map(vol).to_numpy(dtype=float), index=prices.index)

    def __call__(
        self,
        positions: pd.Series,
        prices: pd.Series,
        context: dict | None = None,
    ) -> pd.Series:
        pos = positions.fillna(0.0).astype(float)
        idx = pd.DatetimeIndex(pos.index)
        if idx.tz is None:
            idx_utc = idx.tz_localize("UTC")
        else:
            idx_utc = idx.tz_convert("UTC")

        t_loc = idx_utc.tz_convert(self.tz)
        mins = t_loc.hour * 60 + t_loc.minute
        end_min = self._start_min + self.duration_minutes
        if end_min <= 24 * 60:
            in_win = (mins >= self._start_min) & (mins < end_min)
        else:
            in_win = (mins >= self._start_min) | (mins < (end_min % (24 * 60)))
        active = in_win & (t_loc.dayofweek < 5)

        if self.min_vol_pct > 0.0:
            px = prices.reindex(pos.index).astype(float)
            vol = self._prior_day_vol(px)
            active = active & (vol >= self.min_vol_pct).fillna(False).to_numpy()

        out = pos.to_numpy(dtype=float).copy()
        out[active & (out < self.size)] = self.size
        return pd.Series(out, index=pos.index, name=pos.name, dtype=float)
