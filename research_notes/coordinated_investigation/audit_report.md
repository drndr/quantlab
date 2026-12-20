# Six changes to v4 on XAUUSD

20 December 2026 · Opus 4.6 + Astra 6.3

**Keep v4.** Three changes passed their [original screens](preregistration.md). None showed a
durable improvement. These are repeated comparisons on the same tuning data, with more weight on 2023–25.

| Experiment | NY Sharpe 2020–22 | NY Sharpe 2023–25 | UTC Sharpe 2020–22 | UTC Sharpe 2023–25 | Screen |
|---|---:|---:|---:|---:|---|
| 0 · Frozen v4 | 0.650 | 2.282 | 0.609 | 2.098 | Reference |
| 1 · Remove separation band | 0.689 | 2.262 | 0.643 | 2.078 | Pass |
| 2 · Remove shock exit | 0.744 | 2.202 | 0.701 | 1.953 | Pass |
| 3 · Previous daily close above EMA20 | 0.612 | 2.079 | 0.552 | 1.878 | Reject |
| 4 · Rising hourly ATR | 0.172 | 2.167 | 0.185 | 2.013 | Reject |
| 5 · Require separation band only at entry | 0.652 | 2.283 | 0.610 | 2.099 | Pass |
| 6 · Entries from 13:00 to 17:00 UTC | 0.397 | 1.175 | 0.355 | 1.077 | Reject |

## Would removing the band simplify v4 safely?

The original screen allowed a Sharpe loss of 0.15 per period. Both point estimates passed.
The follow-up uses 5,000 paired bootstrap samples of moving 20-day blocks drawn with replacement (seed 42).
Each row compares the candidate with v4 on identical dates.

| Sample | Day close | Δ Sharpe | Two-sided 95% interval | One-sided 95% lower bound |
|---|---|---:|---:|---:|
| 2020–22 | NY 17:00 | +0.039 | [−0.051, +0.138] | −0.036 |
| 2020–22 | UTC midnight | +0.034 | [−0.045, +0.124] | −0.032 |
| 2023–25 | NY 17:00 | −0.020 | [−0.101, +0.057] | −0.088 |
| 2023–25 | UTC midnight | −0.019 | [−0.094, +0.053] | −0.080 |
| 2023–24 | NY 17:00 | −0.064 | [−0.176, +0.042] | −0.157 |
| 2023–24 | UTC midnight | −0.061 | [−0.164, +0.034] | −0.146 |

Both full periods clear −0.15 under either clock, with moving or circular blocks of 5, 10, 20, 40
or 60 days. Excluding 2025 leaves a borderline result. The one-sided bound clears the margin only
under UTC. The shorter sample increases uncertainty. Annual NY differences were −0.112 in 2023,
−0.010 in 2024 and +0.074 in 2025. Fixed lots also change percentage exposure as equity grows,
which limits what resampling daily returns can tell us.

Removing the band changed 325 / 306 executed bars. During the March–October 2023 decline, maximum
percentage drawdown deepened from 14.68% to 16.83%. The period's maximum dollar drawdown rose from
$287.61 to $298.87. Doubling commission and spread while retaining configured swap gave NY Sharpe
differences of +0.040 / −0.021. A sign-only rule could drop the ATR lookback and band multiplier,
but its weaker drawdown during this episode favours retaining the band pending fresh evidence.

## Other decisions

- **Shock exit.** Removing it passed the five-point drawdown and twice-worst-loss limits. Matched by
  entry, nine changed exits averaged +$9.77 from removal in 2020–22 and eight averaged −$12.17 in
  2023–25. Keep it given the recent losses and small sample. This replicates
  [simplification candidate 3](../../reports/research/v2_simplification.md).
- **Entry-only band.** The corrected gate extended 27 / 28 signal bars before downstream filters.
  Only 1 / 5 executed bars changed, with identical entry timestamps. The tiny gain fails to justify a new rule.
- **New filters.** All three reduced Sharpe in both periods. None beat controls after Holm correction
  across the three worst-period p-values. The table shows unadjusted upper-tail probabilities.

| Control | NY 2020–22 | NY 2023–25 | UTC 2020–22 | UTC 2023–25 |
|---|---:|---:|---:|---:|
| 3 · Random removal | 0.451 | 0.629 | 0.479 | 0.707 |
| 4 · Random removal | 0.942 | 0.389 | 0.942 | 0.341 |
| 6 · All 21 non-wrapping four-hour windows | 0.381 | 0.286 | 0.381 | 0.286 |

For 3 and 4, each of 500 draws removes enough whole v4 trades to match the candidate count.
The controls reuse net trade P&L after verifying entry margin. They cannot mimic truncation or
re-entry. The gates introduced 42 / 28 and 177 / 183 new entry times respectively. A high upper-tail
p-value alone cannot establish harm. The session gate uses the decision bar, with a fill one bar later.

## Corrections and reproduction

The first analysis conflated experiments 1 and 5, counted warm-up bars and mislabelled the daily
EMA rule. The first audit bootstrapped the Sharpe of the return difference. Correcting it to the
difference of Sharpes reversed the full-period non-inferiority finding. The script now separates
the original screen from that post-hoc check, matches shock exits, fixes the entry-held logic and
uses full precision. The initial 200 control draws were extended to 500. If k draws match or beat
the observed Sharpe, p = (k + 1) / 501. Exact enumeration replaces random session draws and counts ties.

Run `python -I research_notes/coordinated_investigation/run_experiments.py` from the repo root in
the project venv. The [results](experiment_results.json) include fingerprints, paired exits, block
sensitivity and both clocks. Engine `cbf7541` introduced NY 17:00 scoring. UTC preserves the original
calendar convention. Both use 252 days. The script loads only tuning periods with normal warm-up.
Data warnings cover 6 / 3 missing weekdays and 1 / 6 intraday gaps. Some dates may be market closures.
