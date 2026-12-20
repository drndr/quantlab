from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

# Margin level = equity / margin in use. A broker calls margin when it falls to 100% and closes
# positions at its stop-out level (IC Markets: 50%). The engine checks margin only on entry and
# never closes a position, so it warns when a run falls below this level (see warn_on_low_margin).
MARGIN_CALL_LEVEL = 1.0
STOP_OUT_LEVEL = 0.5  # IC Markets, diagnostic only

# Optional acceleration
try:
    from numba import njit  # type: ignore
except Exception:  # pragma: no cover
    njit = None  # type: ignore


def prices_to_returns(prices: pd.Series | pd.DataFrame, log: bool = False):
    """Convert prices to returns.

    - If DataFrame: returns per column.
    - If Series: returns per series.
    """
    if log:
        return np.log(prices).diff()
    return prices.pct_change()


def positions_from_signal(
    signal: pd.Series | pd.DataFrame,
    lag: int = 1,
    clip: float | None = 1.0,
    normalize_gross: bool = False,
):
    """Turn a (possibly raw) signal into positions.

    lag=1 means trade on next bar (avoids lookahead if signal uses close).
    normalize_gross: if True (DataFrame), scale so sum(abs(w)) = 1 each timestamp.

    NOTE: This is a helper for turning signals into position *sizes*.
    Execution/accounting should be handled by `backtest_positions_account_margin`.
    """
    pos = signal.shift(lag)
    if clip is not None:
        pos = pos.clip(-clip, clip)

    if normalize_gross and isinstance(pos, pd.DataFrame):
        gross = pos.abs().sum(axis=1)
        pos = pos.div(gross.replace(0.0, np.nan), axis=0).fillna(0.0)

    return pos.fillna(0.0)


def _bt_loop(
    px: np.ndarray,
    units_target: np.ndarray,
    lots_target: np.ndarray,
    initial_capital: float,
    entry_leverage: float | None,
    cost_per_lot: float,
    swap_per_unit: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Account for each fill and the position held since the previous close."""
    n = px.shape[0]
    eq_arr = np.empty(n, dtype=np.float64)
    pnl_arr = np.empty(n, dtype=np.float64)
    costs_arr = np.empty(n, dtype=np.float64)
    units_arr = np.empty(n, dtype=np.float64)
    swap_arr = np.empty(n, dtype=np.float64)

    eq = initial_capital
    prev_price = float(px[0])
    prev_units = 0.0
    prev_lots = 0.0

    for t in range(n):
        price = float(px[t])
        desired_units = float(units_target[t])
        desired_lots = float(lots_target[t])

        if entry_leverage is not None and prev_units == 0.0 and desired_units != 0.0:
            req_margin = abs(desired_units * price) / entry_leverage
            if req_margin > eq:
                desired_units = 0.0
                desired_lots = 0.0

        costs = abs(desired_lots - prev_lots) * cost_per_lot
        swap = prev_units * float(swap_per_unit[t])
        pnl = prev_units * (price - prev_price) - costs - swap
        eq += pnl

        eq_arr[t] = eq
        pnl_arr[t] = pnl
        costs_arr[t] = costs
        units_arr[t] = desired_units
        swap_arr[t] = swap

        prev_price = price
        prev_units = desired_units
        prev_lots = desired_lots

    return eq_arr, pnl_arr, costs_arr, units_arr, swap_arr


_bt_loop_numba = njit(cache=True)(_bt_loop) if njit is not None else None


def margin_levels(price: np.ndarray, equity: np.ndarray, units: np.ndarray, leverage: float) -> np.ndarray:
    """Equity / margin on units carried into each close, including the exit bar."""
    held = np.concatenate([[0.0], units[:-1]])
    margin = np.abs(held * price) / float(leverage)
    return np.divide(equity, margin, out=np.full(len(price), np.inf), where=margin > 0)


def warn_on_low_margin(index: pd.Index, price: np.ndarray, equity: np.ndarray, units: np.ndarray, leverage: float) -> None:
    """Warn if the margin level of an open position falls below MARGIN_CALL_LEVEL at any bar's close.

    `units` are the contract units the engine returns (held from each bar's close), so the position
    open during bar t is units[t-1], measured at bar t's close: before an exit at t fills.
    Closes only: a bar's low can be lower.
    """
    level = margin_levels(price, equity, units, leverage)
    below = np.flatnonzero(level < MARGIN_CALL_LEVEL)
    if not len(below):
        return
    low = int(np.argmin(level))
    margin = abs(units[low - 1] * price[low]) / leverage

    def when(i: int) -> str:
        return pd.Timestamp(index[i]).isoformat(sep=" ", timespec="minutes")

    warnings.warn(
        f"Margin level (equity / margin in use) fell below {MARGIN_CALL_LEVEL:.0%} at {when(below[0])}, "
        f"lowest {level[low]:.0%} at {when(low)} (equity ${equity[low]:,.2f}, margin ${margin:,.2f}). "
        f"A broker would call margin and close the position at its stop-out level (IC Markets: {STOP_OUT_LEVEL:.0%}); "
        "the backtest does neither, so results from then on are not what the account would get.",
        stacklevel=3,
    )


def backtest_positions_account_margin(
    *,
    prices: pd.Series,
    positions_size: pd.Series,
    initial_capital: float = 1000.0,
    leverage: float | None = 20.0,
    lot_per_size: float = 0.01,
    contract_size_per_lot: float = 100.0,
    fee_per_lot: float = 0.0,
    spread_per_lot: float = 0.0,
    lag: int = 1,
    max_size: float | None = 2.0,
    margin_policy: str = "skip_entry",  # skip_entry | allow_negative
    use_numba: bool | None = None,
    swap_per_unit: pd.Series | None = None,
) -> pd.DataFrame:
    """Backtest a 1D strategy using a simple *account + margin* model.

    Model
    -----
    - Strategy emits a *size* series (e.g. 0/1/2 or -1/0/+1). We map to:
        lots = size * lot_per_size
        contract_units = lots * contract_size_per_lot
    - PnL per bar: contract_units_prev * (price[t] - price[t-1]) - costs

    Costs
    -----
    Absolute per-lot (simple + realistic):
        costs = abs(d_lots) * (fee_per_lot + spread_per_lot)

    Swap
    ----
    swap_per_unit: USD per contract unit (oz) held long through a rollover, on the first bar
    after it (engine/swap.py). Charged as contract_units_prev * swap_per_unit. Long only.

    Margin
    ------
    If leverage is not None:
      required_margin = abs(contract_units * price) / leverage

    On entry (flat -> nonzero) if required_margin > equity:
      - skip_entry: remain flat
      - allow_negative: allow (equity can go negative)

    The returned position, lots and contract_units are what was held: 0 on the bars where
    the margin check blocked the entry.

    An open position is never closed for lack of margin (no margin call or stop-out). Instead
    the run warns if equity / required_margin falls below MARGIN_CALL_LEVEL (warn_on_low_margin).

    Notes
    -----
    - lag=1 means the size decided at bar t is applied at t+1.
    - use_numba=False forces Python. Otherwise use Numba when available.
    - Long-only is not enforced here; provide negative sizes if desired.
    """
    if not isinstance(prices, pd.Series) or not isinstance(positions_size, pd.Series):
        raise TypeError("prices and positions_size must be Series")

    px = prices.dropna().astype(float).copy()
    px.index = pd.to_datetime(px.index)
    px = px.sort_index()

    pos = positions_size.reindex(px.index).fillna(0.0).astype(float)
    pos.index = px.index

    if max_size is not None:
        pos = pos.clip(lower=-float(max_size), upper=float(max_size))

    # Engine lag to avoid lookahead.
    if lag:
        pos = pos.shift(int(lag)).fillna(0.0)

    # Positions are expected to already be discrete (e.g. 0/1/2 or -1/0/+1).
    pos_disc = pos.rename("position").astype(float)

    lots = pos_disc * float(lot_per_size)
    contract_units_target = lots * float(contract_size_per_lot)

    # --- Engine loop (python reference or numba accelerated) ---

    px_arr = px.to_numpy(dtype=np.float64)
    units_arr_target = contract_units_target.to_numpy(dtype=np.float64)
    lots_arr_target = lots.to_numpy(dtype=np.float64)

    if swap_per_unit is None:
        swap_in = np.zeros(len(px), dtype=np.float64)
    else:
        swap_in = swap_per_unit.reindex(px.index).fillna(0.0).to_numpy(dtype=np.float64)
        if (pos_disc < 0).any():
            raise ValueError("swap is modelled for long positions only")

    # Disabling the entry check still permits low-margin warnings below.
    entry_leverage = float(leverage) if leverage is not None and margin_policy == "skip_entry" else None
    loop = _bt_loop_numba if use_numba is not False and _bt_loop_numba is not None else _bt_loop
    eq_arr, pnl_arr, costs_arr, units_arr, swap_arr = loop(
        px_arr,
        units_arr_target,
        lots_arr_target,
        float(initial_capital),
        entry_leverage,
        float(fee_per_lot) + float(spread_per_lot),
        swap_in,
    )

    if leverage is not None:
        warn_on_low_margin(px.index, px_arr, eq_arr, units_arr, leverage)

    eq_s = pd.Series(eq_arr, index=px.index, name="equity")
    pnl_s = pd.Series(pnl_arr, index=px.index, name="pnl")
    costs_s = pd.Series(costs_arr, index=px.index, name="costs")
    contract_units_s = pd.Series(units_arr, index=px.index, name="contract_units")

    # A blocked entry holds nothing: without this it would count as a trade and as exposure.
    held = units_arr != 0.0

    eq_prev = eq_s.shift(1)
    ret = (pnl_s / eq_prev.replace(0.0, np.nan)).fillna(0.0)

    return pd.DataFrame(
        {
            "position": pos_disc.where(held, 0.0),
            "lots": lots.where(held, 0.0).astype(float),
            "contract_units": contract_units_s.astype(float),
            "pnl": pnl_s.astype(float),
            "costs": costs_s.astype(float),
            "swap": pd.Series(swap_arr, index=px.index, dtype=float),
            "returns_net": ret.astype(float),
            "equity": eq_s.astype(float),
        }
    )
