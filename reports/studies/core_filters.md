# Do the core filters pick better trades, or only fewer?

18 December 2026 · XAUUSD · tuning periods only · Phases A and B of the trend-following core investigation

**Neither filter clears the bar fixed beforehand, so by the rules the core for the next phase is the crossover alone.
Both filters keep better-than-average crossover bars: selection is positive in both periods, in 4 of 6 years for
`ema_sep` and in all 6 for `nochop`. But the bars they remove rank only around the 76th to 87th percentile of circular
shifts, short of the 95th required. Together the filters make the core profitable in every year at 1 oz:
+20.15% and +159.92%, against the crossover's −11.46% and +163.00%, with far smaller drawdowns.**

## Rules fixed before any run

Written on 18 December 2026 at 11:03, before any run of the configs below. Tuning periods only. No holdouts, no
parameter changes and no stamps. Drawdown is reported, but it rejects nothing.

**Phase A: the core.** [`core.yaml`](../../src/quantlab/configs/studies/core.yaml) is v1 stripped to its
trend-following core, with everything else at v1's settings:

- the EMA 30/110 crossover on 5m closes;
- `ema_sep`, 15m EMA 50/300 with ATR 20 and `sep_k` 0.07;
- `nochop`, 15m EMA 20 with at least 25 of 40 closes above it;
- 1 oz on every trade;
- v1's costs, periods and warm-up.

There is no time filter (no FOMC windows, no June block), no `ema_strength_sizing` and no `shock_exit`.

**Phase B: four variants**, all as above:

| Variant | How it is run |
|---|---|
| Crossover alone | `core.yaml` with `--baseline ma_crossover`; the "MA crossover" row of each timing run |
| Crossover + `ema_sep` | [`core_ema_sep.yaml`](../../src/quantlab/configs/studies/core_ema_sep.yaml) |
| Crossover + `nochop` | [`core_nochop.yaml`](../../src/quantlab/configs/studies/core_nochop.yaml) |
| Crossover + both (the core) | [`core.yaml`](../../src/quantlab/configs/studies/core.yaml) |

Both filters act bar by bar: a filtered run is long only on bars where the crossover is long and the filter's
condition holds. So a filtered run holds a subset of the crossover's bars.

**Hypothesis.** A filter *selects*: the crossover bars it keeps earn more per ounce held than the crossover's bars
on average. The alternative is that it only *holds less*. Its gross is then what keeping the same share of the
crossover's exposure at random would give, and any net gain comes from commission, spread and swap saved.

**Measures**, from `quantlab-rnd timing` for each period and each year. There, gross G = exposure + timing T, a is
the average oz over the window including flat time, and C = commission + spread + swap.

- Share kept: q = a_filter / a_crossover.
- **Selection:** S = T_filter − q × T_crossover. Keeping a random share q of the crossover's bars would give, on
  average, gross q × G_crossover and timing q × T_crossover. So S is what the filter's choice adds beyond holding
  less.
- The filter's net gain over the crossover splits exactly into three parts:
  - thinning, (q − 1) × G_crossover;
  - selection, S;
  - costs saved, C_crossover − C_filter.
- **Shift rank:** the annual shift percentile of the gate increment, the filter's change to the position (filtered
  minus crossover), from `--shifts 10000 --seed 42`.

**Verdict for each filter alone, against the crossover:**

- **Selects:** S > 0 in both periods, S > 0 in at least 4 of the 6 years, and the gate increment at or above the
  95th shift percentile in both periods.
- **Weak:** S > 0 in both periods, but it misses the year count or the percentile.
- **Holds less:** S ≤ 0 in either period.

**Adding one filter to the other.** The core is compared with each single-filter run the same way, with q and S
measured against that run instead of the crossover. Timing gives no shift rank for this comparison, so it
*selects on top* if S > 0 in both periods and in at least 4 of the 6 years.

**Decision this can change: which filters stay in the core for the next phase.**

1. A filter stays only if it selects alone.
2. If both select alone, both stay if each also selects on top of the other. Otherwise only the one with the larger
   S in 2023–25 stays.
3. If exactly one selects, the core is the crossover plus that filter.
4. If neither selects, the core is the crossover alone. The next phase then asks whether the crossover times gold or
   only holds it.

Weak filters do not stay but are reported. A filter that only holds less may still be worth keeping for risk; that
is decided later, with drawdown, not here.

**Context only.** These decide nothing:

- net return, maximum drawdown and Sharpe for each variant;
- trades, time long, costs and profitable years;
- the crossover's own timing and shift percentile.

## Phase A: the core

The core makes +20.15% and +159.92% at 1 oz, with drawdowns of −10.39% and −15.36%. v1 makes +38.58% and +354.78%
with up to 2 oz, the June block, the FOMC windows and the shock exit. The core is profitable in every year from 2020 to
2025. It is long 24% of the time in 2020–22 and 28% in 2023–25, and makes 492 and 510 trades.

## Phase B: the crossover, each filter and both

| 1 oz, configured costs | 2020–22 | 2023–25 | Sharpe | Trades | Time long | Profitable years |
|---|---:|---:|---:|---:|---:|---:|
| Crossover alone | −11.46% (−46.36%) | +163.00% (−37.43%) | −0.08 / 1.27 | 1,180 / 1,113 | 52% / 55% | 3 of 6 |
| + `ema_sep` | +8.45% (−26.32%) | +156.20% (−20.73%) | 0.23 / 1.49 | 711 / 713 | 34% / 38% | 5 of 6 |
| + `nochop` | +13.34% (−16.77%) | +153.36% (−23.68%) | 0.33 / 1.52 | 727 / 738 | 34% / 38% | 3 of 6 |
| + both (the core) | +20.15% (−10.39%) | +159.92% (−15.36%) | 0.53 / 1.78 | 492 / 510 | 24% / 28% | 6 of 6 |

Sharpe, trades and time long are 2020–22 / 2023–25. Each filter on its own cuts the time long by about a third, and
both together by about half. Trades fall a little more: in 2020–22 by 40% with `ema_sep` and 58% with both.

**Gross split**, in USD from $1,000. Exposure is the average oz times gold's price change, and timing is the rest of
the gross:

| USD | Period | Gross | = exposure | + timing | Commission | Spread | Swap | Net |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Crossover alone | 2020–22 | $111 | $157 | −$46 | $83 | $94 | $49 | −$115 |
|  | 2023–25 | $2,034 | $1,376 | $658 | $78 | $89 | $237 | $1,630 |
| + `ema_sep` | 2020–22 | $225 | $102 | $123 | $50 | $57 | $34 | $85 |
|  | 2023–25 | $1,856 | $952 | $903 | $50 | $57 | $187 | $1,562 |
| + `nochop` | 2020–22 | $276 | $102 | $174 | $51 | $58 | $33 | $133 |
|  | 2023–25 | $1,817 | $937 | $881 | $52 | $59 | $173 | $1,534 |
| + both (the core) | 2020–22 | $300 | $73 | $226 | $34 | $39 | $25 | $201 |
|  | 2023–25 | $1,820 | $709 | $1,111 | $36 | $41 | $145 | $1,599 |

The crossover alone pays more in costs than it grosses in 2020–22 ($226 against $111), and its timing is negative
there. In 2023–25 it has the largest exposure gain, because it holds the most gold in a rally.

**The filters' net gain over the crossover**, split into the three parts fixed beforehand:

| Against the crossover, USD | Period | Share kept q | Thinning | Selection S | Costs saved | Net gain |
|---|---|---:|---:|---:|---:|---:|
| + `ema_sep` | 2020–22 | 0.65 | −$39 | +$153 | +$85 | +$199 |
|  | 2023–25 | 0.69 | −$626 | +$448 | +$110 | −$68 |
| + `nochop` | 2020–22 | 0.65 | −$39 | +$204 | +$83 | +$248 |
|  | 2023–25 | 0.68 | −$648 | +$432 | +$120 | −$96 |
| + both (the core) | 2020–22 | 0.47 | −$59 | +$248 | +$127 | +$316 |
|  | 2023–25 | 0.52 | −$986 | +$772 | +$183 | −$31 |

In 2020–22 each filter gains on net, mostly from selection and then costs. In 2023–25 each one loses a little on
net. Holding less gives up much of gold's rally, and selection and lower costs recover most of it.

**By year**, in USD. Each year's selection is measured against that year's own average oz:

| USD | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Net, crossover alone | $107 | −$172 | −$50 | −$72 | $268 | $1,433 |
| Net, + `ema_sep` | $215 | −$169 | $38 | $85 | $174 | $1,302 |
| Net, + `nochop` | $150 | −$0 | −$16 | −$23 | $317 | $1,239 |
| Net, + both (the core) | $175 | $8 | $18 | $91 | $239 | $1,269 |
| Selection S, + `ema_sep` | +$138 | −$62 | +$67 | +$136 | −$3 | +$231 |
| Selection S, + `nochop` | +$78 | +$110 | +$14 | +$31 | +$134 | +$225 |
| Selection S, + both (the core) | +$118 | +$84 | +$38 | +$132 | +$109 | +$450 |

**Against circular shifts** (10,000, seed 42). The gate increment is the filter's change to the crossover's position:

| Annual shift percentile | 2020–22 | 2023–25 |
|---|---:|---:|
| Crossover alone | 41.9 | 94.5 |
| + `ema_sep`: strategy | 67.3 | 97.4 |
| + `ema_sep`: gate increment | 79.2 | 78.1 |
| + `nochop`: strategy | 76.0 | 98.1 |
| + `nochop`: gate increment | 87.1 | 76.0 |
| + both (the core): strategy | 83.1 | 99.1 |
| + both (the core): gate increment | 88.2 | 88.9 |

## Verdicts

| Filter alone | S > 0 in both periods | Years with S > 0 | Increment at ≥ 95th percentile in both | Verdict |
|---|---|---:|---|---|
| + `ema_sep` | yes | 4 of 6 | no (79.2 and 78.1) | **Weak** |
| + `nochop` | yes | 6 of 6 | no (87.1 and 76.0) | **Weak** |

Both filters keep better-than-average crossover bars in both periods, `nochop` in every year. But the bars they remove
rank only around the 76th to 87th percentile of shifts, short of the 95th that was required. So both are weak.

The comparisons on top are reported only, because rule 2 applies only when both filters select alone:

| Added on top, USD | Period | Share kept q | Thinning | Selection S | Costs saved | Net gain | Years with S > 0 |
|---|---|---:|---:|---:|---:|---:|---:|
| `nochop` to `ema_sep` | 2020–22 | 0.72 | −$63 | +$138 | +$42 | +$117 | 5 of 6 |
|  | 2023–25 | 0.74 | −$474 | +$439 | +$73 | +$37 |  |
| `ema_sep` to `nochop` | 2020–22 | 0.72 | −$77 | +$101 | +$44 | +$68 | 6 of 6 |
|  | 2023–25 | 0.76 | −$442 | +$445 | +$63 | +$66 |  |

## Decision

**By the rules fixed beforehand, neither filter stays, and the core for the next phase is the crossover alone.**
The next phase asks whether the crossover times gold or only holds it. Its own timing ranks at the
41.9th and 94.5th shift percentiles. The filters may return for risk, but that is decided later, with drawdown.

## What this means

- **The filters look better than this verdict.** Selection is positive in both periods, and for `nochop` and the pair
  in all six years. Each filter also adds selection on top of the other. On their own, these numbers would suggest a
  real but modest effect.
- **The shift test is the harder bar, and in 2023–25 harder still.** A circular shift moves the removed bars anywhere
  in the period, including where the crossover is flat. The test therefore asks whether the removed bars are worse
  than an average bar, not merely worse than an average crossover bar. In 2023–25 the crossover's own timing is
  strongly positive ($658). Removing a random share of its bars would therefore *lower* timing, and the filters
  must overcome that before they rank high. In 2020–22, where the crossover's timing is slightly negative, the bar is
  slightly lower.
- **Selection has no noise yardstick of its own.** S compares with the average outcome of random thinning, not with
  its spread. The shift percentile is the only measure here with a distribution, and it is the one that falls short.
- **Changing the bar now would be post hoc.** The 95th percentile is the bar the research proposal set for the
  earlier timing studies. If the filters are to stay, the case should rest on evidence these years didn't choose. One option is
  mirrored gold. Another is to keep them as a risk control, judged on drawdown.
- **This is in-sample.** The filters' settings date from February and were chosen on these years, so their
  selection here is, if anything, flattered.
- **Costs matter at this trade count.** At 1 oz the crossover's ~1,180 trades cost about $0.15 each in commission and
  spread. That alone wipes out its 2020–22 gross.

## Reproduction

Code `53c4557` plus this study's configs. Prices `70519237b93a`, calendar and rates
`ab886828771b`. Configs: core `7d7507580b54`, `ema_sep` only `0ffadfb70a27`, `nochop` only `0a08b0679696`.
Holdouts were not run.

Raw results: timing for [the core](raw/core_timing.json), [`ema_sep` only](raw/core_ema_sep_timing.json) and
[`nochop` only](raw/core_nochop_timing.json). The crossover rows are the same in all three. They match
`--baseline ma_crossover` to the cent, and each run's net matches `quantlab-rnd run`.

```
quantlab-rnd run --config src/quantlab/configs/studies/core.yaml --baseline ma_crossover --format text
quantlab-rnd run --config src/quantlab/configs/studies/core_ema_sep.yaml --format text
quantlab-rnd run --config src/quantlab/configs/studies/core_nochop.yaml --format text
quantlab-rnd run --config src/quantlab/configs/studies/core.yaml --format text
quantlab-rnd timing --config src/quantlab/configs/studies/core_ema_sep.yaml --shifts 10000 --seed 42 --format text
quantlab-rnd timing --config src/quantlab/configs/studies/core_nochop.yaml --shifts 10000 --seed 42 --format text
quantlab-rnd timing --config src/quantlab/configs/studies/core.yaml --shifts 10000 --seed 42 --format text
```

S, thinning and costs saved are arithmetic on the timing output's `avg_units`, `timing_pnl`, `gross_pnl`,
`commission`, `spread` and `swap`, using the formulas in the rules.
