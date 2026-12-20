# Preregistration: v4 XAUUSD Trend Strategy Improvement Study

**Date**: 2026-12-20
**Author**: Opus 4.6 (research director)
**Baseline**: v4 — EMA 30/110, 2 oz fixed, pipeline: ema_sep→nochop→time_filter→shock_exit
**Tuning periods**: 2020-22 (P1), 2023-25 (P2). P2 weighs more. Holdouts not used.

## Reviewer consensus

Three independent reviewers scored 20 proposals on economic plausibility, novelty,
overfitting resistance, account risk, and simplicity. No proposal reached ADVANCE (≥6.0
average); all finalists are MARGINAL. Consensus #1: P13 (Daily trend-state permission).

| ID  | Proposal                       | Rev A | Rev B | Rev C | Mean | Verdict  |
|-----|--------------------------------|-------|-------|-------|------|----------|
| P13 | Daily trend-state permission   | 5.70  | 6.50  | 5.35  | 5.85 | Finalist |
| P07 | Volatility expansion (1h ATR)  | 5.40  | 5.05  | 5.40  | 5.28 | Finalist |
| P04 | HTF breakdown exit (entry-held)| 5.60  | 4.85  | 5.10  | 5.18 | Finalist |
| P20 | ema_sep sign-only (ablation)   | 4.75  | 5.20  | 4.65  | 4.87 | Finalist |
| P19 | Shock exit removal (ablation)  | 4.70  | 5.40  | 4.45  | 4.85 | Finalist |
| P11 | London-NY overlap entry window | 4.60* | 5.75  | 5.00  | 5.12 | Finalist |

*Rev A: REJECT (<5.0 imputed as ~4.6 from ranking).

Rejected proposals: P01 (gap-at-entry, redundant with ema_sep), P02 (candle close, noisy),
P03 (delayed exit, hurts MDD), P05 (delayed entry, worse fills), P06 (range expansion,
contradicts P09), P08 (vol-of-vol, second-order), P09 (range compression, contradicts P06),
P10 (structural high, chase risk), P12 (rollover suppression, execution impossibility),
P14 (1h veto, too many free parameters), P15 (spread velocity, redundant with P01),
P16 (pullback depth, sign conflict with P10), P17 (equity halt, no market mechanism),
P18 (whipsaw skip, outcome-conditioned).

## Deduplication

After deduplication, 6 distinct hypotheses remain:
- **Gate candidates** (3): P13 (daily HTF), P07 (vol regime), P11 (session timing)
- **Exit modification** (1): P04 (entry-held ema_sep)
- **Simplification ablations** (2): P20 (remove sep_k band), P19 (remove shock_exit)

No two finalists share the same underlying variable or mechanism.

## Experiment specifications

### EXP-1: P20 — ema_sep sign-only (simplification ablation)

**Hypothesis**: The sep_k band (0.07×ATR) adds no information beyond the sign of the
EMA separation. Removing it (setting sep_k=0) will not degrade performance.

**Modification**: Set `pipeline[0].params.sep_k = 0` in config.

**Parameters (frozen)**:
- All v4 parameters unchanged except sep_k = 0

**Evaluation metrics**: Sharpe, PnL%, MDD%, trade count per period.

**Rejection criterion**: REJECT the simplification if Sharpe drops > 0.15 on EITHER period
compared to v4. Report as "band adds value" if rejected, "band is redundant" if not rejected.

**Controls**: None needed (direct A/B, deterministic).

---

### EXP-2: P19 — Shock exit removal (ablation)

**Hypothesis**: The shock_exit gate contributes less than its 0.6-point Sharpe contribution
suggests, and its value lies in tail-risk protection rather than mean improvement.

**Modification**: Remove `shock_exit` from pipeline.

**Parameters (frozen)**:
- All v4 parameters unchanged, pipeline = [ema_sep, nochop, time_filter]

**Evaluation metrics**: Sharpe, PnL%, MDD%, worst single-trade loss, max consecutive loss,
drawdown depth per period.

**Rejection criterion**: REJECT the removal if MDD worsens by > 5 percentage points on EITHER
period, OR if the worst single-trade loss exceeds 2× the v4 worst trade.
Report as "shock_exit is protective" if rejected, "shock_exit is redundant" if not.

**Controls**: Event-level paired comparison (trades that experienced shock events:
compare hold-to-crossunder P&L vs exit-at-shock P&L).

---

### EXP-3: P13 — Daily trend-state permission gate

**Hypothesis**: Adding a daily-timeframe trend filter (close > EMA-20 on completed daily
bar) will improve risk-adjusted returns by blocking entries during daily downtrends, which
the 15m gates cannot distinguish from choppy uptrends.

**New gate**: `daily_trend`
- Resample 5m closes to daily closes (last bar of each UTC day)
- Compute EMA(20) on daily closes
- Gate ON when previous completed daily close > daily EMA(20)
- Forward-fill to 5m; NaN → blocked

**Parameters (frozen)**:
- ema_period = 20 (standard daily lookback, NOT optimized)
- Pipeline position: BEFORE ema_sep (first gate)

**Evaluation metrics**: Sharpe, PnL%, MDD%, trade count per period.

**Rejection criterion**: REJECT if Sharpe does not improve on BOTH periods compared to v4,
OR if the random-removal control (see below) achieves equal or better Sharpe at the same
trade-count reduction (p ≥ 0.05, one-sided).

**Controls**: Random trade-removal control. Count how many v4 entries the daily_trend gate
removes. Randomly skip the same number of v4 entries, repeat 500 times. The experimental
Sharpe must exceed the 95th percentile of the random distribution on BOTH periods.

---

### EXP-4: P07 — Volatility expansion permission gate

**Hypothesis**: Trend entries during rising volatility regimes (1h ATR increasing) capture
stronger moves. A rising-ATR filter will improve risk-adjusted returns.

**New gate**: `vol_expansion`
- Resample 15m bars to 1h OHLC
- Compute ATR(14) on 1h bars
- Gate ON when previous completed 1h ATR > ATR from 24 1h-bars ago
- Forward-fill to 5m; NaN → blocked

**Parameters (frozen)**:
- atr_period = 14 (standard ATR window)
- lookback_hours = 24 (one full session)
- Pipeline position: AFTER shock_exit (last gate)

**Evaluation metrics**: Sharpe, PnL%, MDD%, trade count per period.

**Rejection criterion**: REJECT if Sharpe does not improve on BOTH periods compared to v4,
OR if random-removal control matches (p ≥ 0.05).

**Controls**: Same random trade-removal control as EXP-3.

---

### EXP-5: P04 — HTF breakdown exit (entry-held ema_sep)

**Hypothesis**: The ema_sep gate currently exits trades too early by requiring the
separation band (0.07×ATR) throughout the hold. Using entry-held semantics — requiring
the band only at entry and exiting only when fast < slow — will capture longer trends
without increasing drawdown.

**Modification**: Replace `ema_sep` with `ema_sep_entry_held`:
- Entry condition: same as v4 (sep > 0.07×ATR)
- Hold condition: fast > slow (sep > 0, ignoring the band)
- Exit: when fast < slow (bearish crossover on 15m EMAs)

**Parameters (frozen)**:
- Same as v4 ema_sep: ema_fast=50, ema_slow=300, atr_n=20, sep_k=0.07
- entry_held = True (new)

**Evaluation metrics**: Sharpe, PnL%, MDD%, average trade duration, average winning trade,
average losing trade, trade count per period.

**Rejection criterion**: REJECT if Sharpe does not improve on EITHER period, OR if MDD
worsens by > 3 percentage points on either period.

**Controls**: None (deterministic A/B, same entries but different hold durations).

---

### EXP-6: P11 — London-NY overlap entry window

**Hypothesis**: Entries during the London-NY session overlap (13:00-17:00 UTC) capture
higher-liquidity moves with tighter effective spreads. Restricting entries to this window
improves risk-adjusted returns.

**New gate**: `overlap_window`
- Gate ON when bar timestamp (UTC hour) is in [13, 17) — i.e. 13:00, 13:05, ..., 16:55
- Entry-held: only blocks NEW entries outside the window; existing positions are unaffected
- Forward-fill within trade segments

**Parameters (frozen)**:
- start_hour = 13 (London afternoon, NY morning)
- end_hour = 17 (NY close of European session)
- entry_held = True

**Evaluation metrics**: Sharpe, PnL%, MDD%, trade count per period.

**Rejection criterion**: REJECT if Sharpe does not improve on BOTH periods, OR if
random time-of-day control matches (p ≥ 0.05). The random control uses a randomly placed
4-hour window (same width) for each trial.

**Controls**: Random time-of-day control. For each of 500 trials, choose a random 4-hour
window, apply the same entry-held gate, and compare. The experimental Sharpe must exceed
the 95th percentile.

---

## Multiple-comparison correction

With 6 experiments, Holm-Bonferroni correction applies to the random-control p-values
(EXP-3, EXP-4, EXP-6). The ablations (EXP-1, EXP-2) and deterministic comparison (EXP-5)
use fixed thresholds that don't require p-value adjustment.

For the 3 p-value experiments, Holm-Bonferroni: sort p-values ascending, compare the k-th
smallest to α/(3-k+1) where α=0.05.

## Decision framework

- If 0 experiments pass: "No improvement demonstrated." Valid outcome.
- If 1-2 pass: Report as candidates for further investigation (Phase 5).
- If 3+ pass: Unlikely given prior research; scrutinize for systematic bias.

An experiment that passes all criteria here still requires Phase 5 (independent replication
and adversarial attack) before being considered for adoption.
