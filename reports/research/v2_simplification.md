# Can v1 lose settings without losing its results?

18 December 2026 · XAUUSD · tuning periods only · reference: frozen v1

**On the tuning years, yes. The simplest of the seven candidates, with constant 2 oz, no shock exit and no FOMC
windows, passed the screen and the robustness checks fixed beforehand. It has 11 active settings instead of 19. It
makes +50.46% and +340.53%, against v1's +38.58% and +354.78%. Its drawdown improves in 2020–22 (−15.40%) and worsens
in 2023–25 (−17.69%). The June block stays. Opened afterwards, both holdouts were worse than v1's, so the finalist was
not adopted. v1 stays in `current.yaml`, and nothing is stamped.**

## Rules fixed before any run

Written on 18 December 2026, before any of the runs below. v1 is the frozen stamp
[`trend_based_gates_v1`](../../src/quantlab/configs/research/trend_based_gates_v1.yaml). Tuning periods only; no
holdouts, no stamps, and no setting changed except the ones listed.

**Candidates.** Every combination of three removals, as changes to v1 in
[`v2_simplification.yaml`](../../src/quantlab/configs/sweeps/v2_simplification.yaml):

- **Constant 2 oz:** `size_base: 2.0`, so every trade gets 2 oz and the sizing gate's EMAs and ATR no longer matter.
- **No shock exit:** `shock_exit_abs_ret: 0.0`. Its sigma rule is already off, so the gate does nothing.
- **No FOMC windows:** `time_filter.events: {}`. The June block stays.

Active settings are counted as in the journal's Configuration table. v1 has 19: base EMAs 2, `ema_sep` 4, `nochop` 3,
time filter 3, sizing 6 and shock exit 1. Constant 2 oz leaves one sizing setting (−5), no shock exit removes 1 and no
FOMC windows removes 2.

| Selection order | Constant 2 oz | No shock exit | No FOMC windows | Active settings |
|---|---|---|---|---:|
| 1 | yes | yes | yes | 11 |
| 2 | yes | | yes | 12 |
| 3 | yes | yes | | 13 |
| 4 | yes | | | 14 |
| 5 | | yes | yes | 16 |
| 6 | | | yes | 17 |
| 7 | | yes | | 18 |
| v1 | | | | 19 |

**Screen.** Each candidate is compared with v1 from the same sweep:

1. Fewer active settings than v1.
2. Net return at least 90% of v1's in each period.
3. Maximum drawdown within 20% in both periods, at the configured costs.
4. A positive return in both periods with $0.10/oz more per side (`spread_per_lot: 14`).

The **finalist** is the first candidate in the selection order that passes the screen. If none passes, v1 stays.

**Robustness, finalist only.** The 25 settings of v1's sensitivity study (`sep_k` 0.03–0.11, `min_closes` 21–29), at
the configured costs:

5. Profitable in both periods in at least 24 of 25 settings.
6. Within the 20% cap in at least as many settings as v1 in each period: 6/25 in 2020–22 and 25/25 in 2023–25, from
   [`v1_neighbourhood.json`](raw/v1_neighbourhood.json). These counts measure sensitivity to the settings, not
   statistical noise.

If the finalist fails 5 or 6, v1 stays, and the runners-up are not tried.

**June.** v1 is run 13 times, blocking no month or exactly one
([`v1_months.yaml`](../../src/quantlab/configs/sweeps/v1_months.yaml)). June is **distinct** if blocking it gives the
highest net return of the 12 single-month blocks in both periods. The June block stays unless June is not distinct
and v1 with no month blocked keeps at least 90% of v1's return with drawdown within 20% in both periods. Only then is
the finalist rerun without the June block, through the same screen and robustness checks. If it fails any of them,
the June block stays. The 20% cap binds in every case.

**Diagnostics only.** These decide nothing:

- slippage breakeven per side for v1 and the finalist (`spread_per_lot` 4 to 54, as on 15 December);
- timing and mirrored timing with 10,000 shifts and seed 42;
- the finalist's neighbourhood at +$0.10/oz.

## Screen

Net return from $1,000 (maximum drawdown), at the configured costs and with $0.10/oz more per side. The floors are
+34.72% and +319.30%, 90% of v1's.

| Order | Constant 2 oz | No shock exit | No FOMC | Settings | 2020–22 | 2023–25 | Stressed 2020–22 | Stressed 2023–25 | Screen |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | yes | yes | yes | 11 | +50.46% (−15.40%) | +340.53% (−17.69%) | +32.08% | +321.61% | **pass: finalist** |
| 2 | yes |  | yes | 12 | +41.67% (−16.23%) | +350.27% (−15.52%) | +23.29% | +331.35% | pass |
| 3 | yes | yes |  | 13 | +49.22% (−14.84%) | +344.07% (−16.83%) | +30.80% | +324.99% | pass |
| 4 | yes |  |  | 14 | +40.43% (−15.64%) | +353.81% (−14.68%) | +22.01% | +334.73% | pass |
| 5 |  | yes | yes | 16 | +48.53% (−17.03%) | +341.51% (−17.96%) | +30.83% | +323.01% | pass |
| 6 |  |  | yes | 17 | +39.38% (−17.69%) | +351.24% (−15.81%) | +21.68% | +332.74% | pass |
| 7 |  | yes |  | 18 | +47.74% (−16.49%) | +345.04% (−17.11%) | +30.00% | +326.38% | pass |
| v1 | | | | 19 | +38.58% (−17.13%) | +354.78% (−14.97%) | +20.84% | +336.12% | reference |

All 7 candidates pass, so the screen does not discriminate and the selection order picks the finalist. The
effects are consistent across combinations. Dropping the shock exit adds about 9 points in 2020–22, costs about 10 in
2023–25, and deepens the 2023–25 drawdown by about 2 points. Constant 2 oz and dropping the FOMC windows each change
little. The rows reproduce the one-change runs of 14 December exactly, which confirms that the settings remove
what they should.

## Robustness of the finalist

v1's column is the stored benchmark. The finalist's column is the same 25 settings around the finalist
([`v2_finalist_neighbourhood.yaml`](../../src/quantlab/configs/sweeps/v2_finalist_neighbourhood.yaml)).

| 25 neighbouring settings | v1 | Finalist | Needed |
|---|---:|---:|---:|
| Profitable in both periods | 25/25 | 25/25 | 24/25 |
| Within 20% drawdown, 2020–22 | 6/25 | 15/25 | 6/25 |
| Within 20% drawdown, 2023–25 | 25/25 | 25/25 | 25/25 |
| Median return, 2020–22 | +33.42% | +48.68% | |
| Median return, 2023–25 | +355.96% | +340.53% | |
| Median drawdown, 2020–22 | −22.23% | −18.74% | |
| Median drawdown, 2023–25 | −14.48% | −17.07% | |
| *At +$0.10/oz: within 20%, 2020–22* | *0/25* | *0/25* | *diagnostic* |
| *At +$0.10/oz: within 20%, 2023–25* | *25/25* | *18/25* | *diagnostic* |

The finalist passes both checks. The stressed rows are diagnostics, but they show the main cost: in 2023–25, 7 of the
25 settings break the 20% cap at +$0.10/oz, where v1 had none.

## June

v1 blocking no month, or exactly one:

| Month blocked | 2020–22 | 2023–25 | Within 20% in both |
|---|---:|---:|---|
| None | +27.24% (−19.28%) | +336.56% (−23.73%) |  |
| January | +11.29% (−25.89%) | +312.32% (−24.27%) |  |
| February | +8.06% (−25.45%) | +336.41% (−23.21%) |  |
| March | +26.54% (−18.83%) | +270.41% (−34.00%) |  |
| April | +14.00% (−23.42%) | +285.28% (−22.29%) |  |
| May | +16.49% (−26.11%) | +302.82% (−20.15%) |  |
| **June** | +38.58% (−17.13%) | +354.78% (−14.97%) | yes |
| July | +33.07% (−17.75%) | +314.61% (−20.99%) |  |
| August | +21.79% (−22.00%) | +359.80% (−26.24%) |  |
| September | +47.15% (−14.40%) | +291.16% (−23.59%) |  |
| October | +25.07% (−20.63%) | +262.25% (−23.96%) |  |
| November | +34.60% (−18.30%) | +299.04% (−23.73%) |  |
| December | +20.63% (−22.50%) | +313.51% (−23.73%) |  |

Blocking June ranks 2nd of 12 in both periods. The best month differs by period: September in 2020–22 and August in
2023–25. In the other period they rank 9th and 7th. June is the only single block within the cap in both periods. By the
rule fixed beforehand, June is not distinct, because it is not the best in both. Blocking no month makes
+27.24%, below the floor, and draws down −23.73% in 2023–25, beyond the cap. **So the June block stays**, and the
finalist was not rerun without it.

A single blocked month moves the result a lot: from +8.06% to +47.15% in 2020–22, and from +262.25% to +359.80% in 2023–25.
For v1, meeting the cap depends on a month chosen on these same years. That was shown only for v1: the finalist was
never run without the June block, so how much it depends on June is untested.

## Diagnostics

These decide nothing.

**Slippage breakeven, per side, on top of the configured costs.** In 2020–22, v1 breaks even at $0.22/oz and the
finalist at $0.27, interpolated between +$0.20 and +$0.30. In 2023–25 both stay profitable at +$1.00 and lose about 80%
at +$1.50. The rules planned `spread_per_lot` 4 to 54. The grid was extended to 254 (+$2.50) because 2023–25 was
still profitable at 54. The account runs down
between the two, so a single breakeven figure would mislead. The journal's "about $1.90" of 15 December was a straight-line
estimate, and these direct runs don't support it.

**Timing**, 10,000 shifts, seed 42, compared with v1:

| Annual shift percentile | v1, 2020–22 | Finalist, 2020–22 | v1, 2023–25 | Finalist, 2023–25 |
|---|---:|---:|---:|---:|
| Strategy, gold | 83.7 | 88.6 | 99.4 | 99.3 |
| Gate increment, gold | 88.7 | 92.0 | 96.0 | 94.0 |
| Net, gold | $386 | $505 | $3,548 | $3,405 |
| Strategy, mirrored gold | 96.9 | 89.5 | 69.2 | 69.3 |
| Gate increment, mirrored gold | 97.0 | 88.3 | 34.2 | 32.2 |
| Net, mirrored gold | $330 | $131 | −$357 | −$387 |

On gold the finalist's strategy ranks a little higher in 2020–22 (88.6 against 83.7) and the same in 2023–25 (99.3
against 99.4). Its gate increment drops below 95 in 2023–25 (94.0 against 96.0). On the mirror it ranks lower in 2020–22,
where it nets $131 against v1's $330. Neither version clears 95% in both periods, so the earlier verdict stands.

## What this means

- **On the tuning years, the finalist is simpler, not better.** It keeps v1's results with 8 fewer settings: total 390.99% against
  393.36%. Risk moves from 2020–22 to 2023–25, mostly because the shock exit is gone.
- **The comparison is in-sample.** The three removals were proposed after the 14 December ablation on the same years.
  Removing settings that did little limits that selection but does not remove it.
- **June remains the biggest fitted choice.** v1's cap depends on it, and it was picked on these years. The finalist
  was never tested without June.
- **The timing question is unchanged.** Dropping three settings neither creates nor removes the period dependence seen in
  the shift and mirror studies.

## Holdouts, opened afterwards

Run at the user's request after the checks above, on the same data for both: prices to 13 December 2026 (`729e725ad1f4`),
calendar and rates `e5da0bcc6b6d`. Return (maximum drawdown), Sharpe:

| Holdout | v1 | Finalist |
|---|---:|---:|
| 2019 | −5.58% (−22.06%), −0.28 | −8.36% (−24.53%), −0.43 |
| 2026 | +153.49% (−18.27%), 1.72 | +94.42% (−29.17%), 1.28 |

The finalist is worse in both. In 2026 its drawdown of −29.17% breaks the 20% cap, where v1 stayed at −18.27%. The
checks fixed in advance didn't include the holdouts, so their outcome stands. But they are the only years here
outside the tuning periods, and they go against the finalist. They are not wholly untouched by selection, though.
February's strategy selection, which produced v1's rules and parameters, used 1 January to 25 February 2026 (journal,
21 November). So early 2026 may flatter v1's settings, including the three the finalist removes. The journal records
no selection on 2019. Which removal is responsible isn't known. Finding out would use the holdouts to choose between
candidates, which would turn them into tuning data.

## Decision

**v1 stays.** The rules fixed beforehand adopted the finalist, and they did not include the holdouts. The finalist
was rejected after them, so this decision departs from those rules on evidence they didn't cover. It also spends
part of the holdouts. They have now been used once to choose between v1 and the finalist, so they are weaker
evidence for v1 from here on.

`current.yaml` is back to v1. The finalist is kept only to reproduce this report, as
[`studies/v2_finalist.yaml`](../../src/quantlab/configs/studies/v2_finalist.yaml), the same config (hash
`f7b70e8c840b`) that `current.yaml` held during the study. It is not a stamp.

## Reproduction

Configs: v1 `fa59ab3aa307`, finalist `f7b70e8c840b`.

- **Screen and months:** code `69d209f` with this study's sweep files.
- **Finalist neighbourhood, slippage and timing:** first run at `69d209f` with the finalist in `current.yaml`. Rerun at
  `53c4557` from `studies/v2_finalist.yaml` with identical results, and the raw files are the reruns.
- **Holdouts:** run at `9578560`.
- **Data fingerprints:** the tuning periods give prices `70519237b93a` and calendar and rates `ab886828771b`. Loading
  the holdouts as well gives `729e725ad1f4` and `e5da0bcc6b6d`, because the fingerprints cover the data loaded.

Raw results:
- [screen](raw/v2_simplification.json)
- [months](raw/v1_months.json)
- [finalist neighbourhood](raw/v2_finalist_neighbourhood.json)
- slippage for [v1](raw/v1_slippage.json) and [the finalist](raw/v2_finalist_slippage.json)
- the finalist's timing on [gold](raw/v2_finalist_timing.json) and [mirrored gold](raw/v2_finalist_timing_mirror.json)

```
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v2_simplification.yaml --per-period --format text
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v1_months.yaml --per-period --format text
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v2_finalist_neighbourhood.yaml --format text
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v1_slippage.yaml --per-period --format text
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v2_finalist_slippage.yaml --per-period --format text
quantlab-rnd timing --config src/quantlab/configs/studies/v2_finalist.yaml --shifts 10000 --seed 42 --format text
quantlab-rnd timing --config src/quantlab/configs/studies/v2_finalist.yaml --shifts 10000 --seed 42 --mirror --format text
quantlab-rnd run --config src/quantlab/configs/studies/v2_finalist.yaml --with-holdout 2019 2026 --format text
```

For v1's columns, run the last three with `--config src/quantlab/configs/research/trend_based_gates_v1.yaml`.
