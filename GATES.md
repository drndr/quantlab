# Gates

The strategy (`TrendStrategyWithGates`) starts from a base signal and passes it through
the gates listed under `pipeline:` in the config, in that order. Each gate takes the position
series and returns a changed one: it can block entries, force the position flat, or change its size.

- **Position size:** 0 = flat, 1 = 0.01 lot (1 oz), 2 = 0.02 lot. Long only; the engine caps size at 2.
- **Timing:** a gate decides at a bar's close, using data up to that close. The engine fills the
  decision at the next bar's close (5 minutes later). Gates add no delay of their own.
- **No lookahead, tested:** [tests/test_gate_truncation.py](tests/test_gate_truncation.py) computes
  each gate's positions on data cut off at many bars and checks they match the full-data positions
  up to the cut. A new gate needs a case there (the test fails until it has one).
- **15-minute data:** gates marked *15m* compute on 15-minute bars (stamped at their close) and apply
  the last finished 15-minute value to each 5-minute bar.
- **Order matters:** e.g. sizing after the filters, the shock exit last.

Results of switching gates on and off are in [JOURNAL.md](JOURNAL.md).

## Overview

| Gate | Type | In `current.yaml` | What it does |
|---|---|---|---|
| *base signal* | signal | yes (EMA 30/110, size 2) | Long while the fast moving average is above the slow one |
| `ema_sep` | entry filter, 15m | yes | Only long when the 15m EMAs are clearly apart (trend, not chop) |
| `nochop` | entry filter, 15m | yes | Only long when most recent 15m closes are above their EMA |
| `htf_confirm` | entry filter, 15m | no | Only long when the 15m SMA fast is above slow |
| `corr` | entry filter + sizing | no | Only enter when gold's correlation with silver/EURUSD is stable; size by confirmations |
| `time_filter` | force flat | yes | Flat around calendar events (FOMC) and in blocked months (June) |
| `clock_block` | force flat / entry block | yes | Flat (or block new entries) during a scheduled local-clock window (e.g. LBMA AM fix) |
| `fix_bounce` | overlay | no (v5) | Long during a scheduled local-clock window, optionally gated by prior-day volatility |
| `ema_strength_sizing` | sizing, 15m | no (v1, v3) | Size 2 instead of 1 when the trend is strong at entry |
| `seasonality_cap` | sizing | no | Cap the size in chosen months |
| `churn` | entry control | no | Enter only once the signal has been on for N bars; cooldown after an exit |
| `shock_exit` | exit | yes | Exit when one 5m bar moves more than a threshold |
| `mid_loss_limiter` | exit | no | Exit losing trades in a mid-duration band |
| `no_recovery_exit` | exit | no | Exit if a trade isn't above a return after N bars |
| `profit_milestone` | exit | no | Exit if a trade never reached a profit milestone by N bars |
| `rolling_max_exit` | exit | no | Exit if a trade's recent best return is too low |

## Base signal

Trend following, the only one the gates can run on so far.

`trend: {fast, slow, ma_kind, size}` on 5-minute closes: position 1 while MA(fast) > MA(slow), else 0.
`ma_kind` is `ema` or `sma`. Canonical: EMA 30/110.
`size` (default 1) multiplies the position after the last gate, so the gates still see 0/1 and a sizing gate's
sizes are multiplied by it. It is 1 or 2, a whole number of the smallest position (0.01 lot).
`current.yaml` and `trend_based_gates_v4` use `size: 2` with no sizing gate: every trade at 2 oz.

## Entry filters

### `ema_sep` *(15m)*
**Purpose:** stay out of choppy, directionless markets.
**How:** on 15m bars, long is allowed only if EMA(`ema_fast`) > EMA(`ema_slow`) **and** their gap is
more than `sep_k` × ATR(`atr_n`). Otherwise the position is forced to 0.
**Canonical:** `ema_fast 50, ema_slow 300, atr_n 20, sep_k 0.07`.

### `nochop` *(15m)*
**Purpose:** require a sustained trend, not one cross.
**How:** counts the 15m closes above EMA(`ema`) over the last `lookback` bars; long is allowed only if
the count is at least `min_closes`. With `entry_held: true` it is checked at entry only and the trade
is then kept (in that mode the size is reset to 1).
**Canonical:** `ema 20, lookback 40, min_closes 25, entry_held false`.

### `htf_confirm` *(15m)*
**Purpose:** confirm the 5m trend with the 15m trend.
**How:** long is allowed only while 15m SMA(`fast`) > SMA(`slow`).
**Status:** dropped from the canonical config in February.

### `corr`
**Purpose:** only trade when gold moves in a stable relationship with silver (XAGUSD) and the euro (EURUSD).
**How:** rolling correlation of 5m returns with each; "stable" when |corr| ≥ `*_min_abs` and the sign
flipped at most `*_max_flips` times over `*_flip_lookback` bars. An entry needs one (`logic: or`) or both
(`and`) stable; the trade is then held. Size is `confirm_size_one` with one confirmation and
`confirm_size_both` with both.
**Status:** not canonical; needs XAGUSD and EURUSD data (not downloaded). Its stability check uses the
previous bar, one bar more than the timing rule. Not covered by the golden test.

## Time filter

### `time_filter`
**Purpose:** avoid holding through market shocks and a weak season.
**How:** settings live in the config's top-level `time_filter:` block (the gate has no params):
- `events: {FOMC: {pre_hours, post_hours}}` → flat from `pre_hours` before to `post_hours` after each
  event in `data/econ_calendar/events.csv` (New York time, daylight saving handled).
- `months: {block: [6]}` → flat for whole months.

No position is held at any time inside a blocked window, measured in clock time: the exit fills at
the close of the bar before the window, a position is never carried over a weekend or holiday into
it, and near the end of the data the window is assumed to continue. Bars belong to the time span
they close, so a month block covers exactly that month.
The run fails if a configured event isn't in the calendar or the calendar doesn't cover the period.
**Canonical:** FOMC 2h before / 0.5h after; June blocked.
**Unscheduled events** (`scheduled` = no in the calendar: 2019-10-11, the 2020 emergency actions) have no
"before" window, and only decisions made after the release react to them. A position held when one hits
is closed at the next decision and stays out until `post_hours` have passed.

### `clock_block`
**Purpose:** avoid holding long positions through recurring intraday selling pressure (in v6, the 10:30 `Europe/London` LBMA AM gold auction).
**How:** blocks weekday (when `weekdays_only: true`) decision bars in `[start_hhmm, start_hhmm + duration_minutes)` in `tz` (DST-aware; wraps cleanly across midnight). Under the engine's one-bar lag on 5m bars, `start_hhmm: "10:20"` and `duration_minutes: 10` zeroes decisions on 10:20 and 10:25 London, exiting at the 10:25 close and re-entering at the 10:35 close (holding 0 oz across 10:25–10:35 London). Supports `mode: "force_flat"` (zeroes all positions during the window; place after `shock_exit` so temporary exits do not split segments upstream of it) and `mode: "suppress_entry"` (blocks new entries during the window without closing open trades).
**Canonical (v6):** `start_hhmm "10:20", duration_minutes 10, tz "Europe/London", weekdays_only true, mode "force_flat"`, placed after `shock_exit`.

## Sizing

### `ema_strength_sizing` *(15m)*
**Purpose:** take more risk when the trend is strong.
**How:** at each entry, if 15m EMA(`ema_fast`) − EMA(`ema_slow`) > `strong_k` × ATR(`atr_n`) on the
**previous** bar, the trade gets `size_strong`, otherwise `size_base`; the size is kept for the whole trade.
It never creates entries.
**Canonical:** `ema_fast 40, ema_slow 300, atr_n 20, strong_k 0.2, size_base 1.0, size_strong 2.0`.

### `seasonality_cap`
**Purpose:** limit size in historically weak months.
**How:** `month_size_cap: {6: 1.0}` caps the size in June at 1. Replaced in February by blocking June
in `time_filter`.

## Entry control

### `churn`
**Purpose:** cut quick in-and-out trades.
**How:** an entry waits until the signal has been on for `min_on_bars` bars; after an exit, new entries
are blocked for `cooldown_bars` bars (the whole would-be trade is dropped). So `min_on_bars: D + 1` enters D bars
late, and a signal on for fewer bars never trades. Exits are unchanged. Bars are counted, not clock time.
Used as a fixed entry delay in [the delay study](reports/research/core_delay.md).

## Exits

### `shock_exit`
**Purpose:** get out after a violent bar.
**How:** a shock is a 5m bar return with |return| ≥ `shock_exit_abs_ret`, or ≥ `shock_exit_sigma_k` ×
its rolling standard deviation over `shock_exit_sigma_window` bars. The rest of the trade is closed from
the shock bar (filled at the next bar's close); `shock_cooldown_bars` blocks entries for a while after.
Both directions count, so an up-spike also exits (it works like a take-profit).
**Canonical:** `shock_exit_abs_ret 0.007` (0.7%), no sigma, no cooldown.

### `mid_loss_limiter`, `no_recovery_exit`, `profit_milestone`, `rolling_max_exit`
**Purpose:** cut trades that go nowhere, from February's trade-duration analysis.
**How:** based on the unrealised return since entry (price / entry signal price − 1):
- `mid_loss_limiter`: exit if `min_bars` ≤ bars in trade ≤ `max_bars` and return ≤ `stop_ret`.
- `no_recovery_exit`: exit if bars in trade ≥ `bar_n` and return ≤ `min_ret`.
- `profit_milestone`: exit if bars in trade ≥ `bar_n` and the best return so far < `milestone_ret`.
- `rolling_max_exit`: exit if bars in trade ≥ `min_bars` and the best return over the last `window_bars` < `min_peak_ret`.

**Status:** not canonical. They use the previous bar's values (one bar more than the timing rule) and
measure from the signal price, not the fill price.

## Overlays

### `fix_bounce`
**Purpose:** test a long overlay during a scheduled local-clock window (in v5, hypothesised post-auction unwind after the 15:00 `Europe/London` LBMA PM gold fix, which clears in variable-duration 45-second rounds).
**How:** raises flat or smaller positions to at least `size` on weekday decision bars in `[start_hhmm, start_hhmm + duration_minutes)` in `tz` (DST-aware). Under the engine's one-bar lag on 5m bars, `start_hhmm: "15:00"` and `duration_minutes: 25` sets decisions on 15:00–15:20 London, entering at the 15:05 close and exiting at the 15:30 close. When `min_vol_pct > 0`, the overlay activates only if trailing daily close-to-close realized volatility over the preceding `vol_days` completed New York 17:00 trading days (annualised with √252, in %) is at least `min_vol_pct`. Placed before `time_filter` and `shock_exit` so FOMC windows, blocked months, and shock exits apply to it automatically.
**Stamp (v5):** `start_hhmm "15:00", duration_minutes 25, tz "Europe/London", vol_days 10, min_vol_pct 16.0, size 1.0` (scaled to 2 oz by `trend.size: 2.0`).

## Adding a gate

1. Add a class under `src/quantlab/strategies/gates/` and register it:

```python
from quantlab.strategies.gates.registry import register_gate

@register_gate("my_gate")
class MyGate:
    data_requirements: dict[str, str] = {}  # e.g. {"bars_15m": "15-minute OHLC"}
    def __init__(self, **params): ...
    @property
    def name(self) -> str: ...
    def __call__(self, positions, prices, context=None): ...  # returns the new position series
```

2. Add its typed params to `src/quantlab/configs/schema.py` (unknown keys are rejected).
3. Add a golden case in `tests/regression/test_golden.py` (the test fails until every gate has one).
4. Describe it here.
