# Does v1's timing survive on mirrored gold?

18 December 2026 · XAUUSD · [v1](../../src/quantlab/configs/research/trend_based_gates_v1.yaml) ·
follows [shifted timing](v1_shifted_timing.md)

**On mirrored gold the two periods swap roles. v1's timing beats 96.9% of annual shifts in 2020–22, up from
83.7%, and 69.2% in 2023–25, down from 99.4%. It stays positive in both, but it is again exceptional in one
period only. Mirroring hardly changes the ungated signal, so what it tests is the gates. They add timing on the
mirror in 2020–22 but take it away in 2023–25.**

## Method

Every price P becomes P0²/P, where P0 is the period's first evaluation close: $1,520.745 at 23:05 UTC on 1 January
2020, and $1,827.70 at 23:05 UTC on 2 January 2023. The 21-day warm-up is mirrored too. Each period opens at the same
price, and every log return changes sign, so gold's falls become rises of the same size. A 15-minute bar's high
comes from its mirrored low, and its low from its mirrored high. Timestamps, the calendar, the costs and v1's rules
are unchanged.

v1's gates read only gold, through EMAs, ratios to ATR and 5-minute returns, so they apply as they are. A config whose
gates read silver or EUR/USD is refused, because those prices would stay unmirrored. v1 is long-only, so on the
mirror it is roughly v1 trading gold's falls from the short side.

The shift study is the same as before: global percentiles are exact, and annual and quarterly ones use 10,000 random
combinations (seed 42). The gate increment is gated 1 oz minus the ungated MA crossover, shift by shift.

## Timing

Percentile among shifts (share of shifts below the actual timing), and the actual timing in USD:

| | 2020–22 gold | 2020–22 mirrored | 2023–25 gold | 2023–25 mirrored |
|---|---:|---:|---:|---:|
| **v1, annual (primary)** | **83.7** | **96.9** | **99.4** | **69.2** |
| v1, global (exact) | 85.33 | 97.57 | 99.76 | 71.51 |
| v1, quarterly | 77.8 | 93.2 | 99.1 | 62.2 |
| Gated 1 oz, annual | 84.7 | 97.4 | 99.4 | 71.2 |
| MA crossover, annual | 41.9 | 44.9 | 94.5 | 78.6 |
| **Gate increment, annual** | **88.7** | **97.0** | **96.0** | **34.2** |
| v1 timing within years, USD | 414 | 538 | 2,527 | 122 |
| Gate increment within years, USD | 278 | 325 | 635 | −61 |

Annual percentiles by year:

| Year | v1 | v1 mirrored | Gate increment | mirrored | MA crossover | mirrored |
|---|---:|---:|---:|---:|---:|---:|
| 2020 | 74.6 | 75.8 | 78.5 | 79.2 | 44.5 | 49.5 |
| 2021 | 70.3 | 86.1 | 87.8 | 89.4 | 29.5 | 29.3 |
| 2022 | 72.0 | 97.2 | 58.5 | 91.9 | 61.8 | 61.0 |
| 2023 | 97.7 | 70.1 | 99.5 | 86.6 | 26.4 | 27.6 |
| 2024 | 91.8 | 50.4 | 78.1 | 35.7 | 70.7 | 68.0 |
| 2025 | 99.4 | 60.1 | 76.3 | 3.7 | 97.2 | 96.9 |

## Exposure and profit

v1, USD, from $1,000 with fixed lots. Costs are commission, spread and swap.

| | 2020–22 gold | 2020–22 mirrored | 2023–25 gold | 2023–25 mirrored |
|---|---:|---:|---:|---:|
| Gold, $/oz over the period | +303 | −253 | +2,491 | −1,054 |
| Price range, $/oz | 1,454–2,072 | 1,116–1,591 | 1,807–4,549 | 734–1,849 |
| Time long | 22.3% | 17.8% | 26.4% | 15.0% |
| Average oz | 0.43 | 0.34 | 0.52 | 0.28 |
| Trades | 461 | 399 | 477 | 341 |
| Exposure | +130 | −86 | +1,287 | −300 |
| Timing | +433 | +561 | +2,668 | +143 |
| Gross | +563 | +475 | +3,955 | −157 |
| Costs | −177 | −145 | −407 | −200 |
| **Net** | **+386** | **+330** | **+3,548** | **−357** |
| Passive at the same average oz, net | +88 | −110 | +1,052 | −371 |

## Crossover and gates on mirrored 2023–25

| Mirrored 2023–25, USD | MA crossover | Gated 1 oz | Gates' effect |
|---|---:|---:|---:|
| Time long | 44.7% | 15.0% | |
| Trades | 1,113 | 341 | |
| Exposure, year by year | −462 | −149 | +313 |
| Timing within years | +132 | +71 | −61 |
| Gross | −330 | −78 | +252 |
| Commission and spread | −167 | −51 | +116 |
| Swap | −127 | −53 | +74 |
| **Net** | **−624** | **−182** | **+442** |

The gates cut the crossover's net loss by $442 while their timing is $61 worse, so the gain is not timing ability.
$313 of it is exposure: the gated rule is long a falling asset a third as often. On rising gold the same
restraint cost money; in 2023–25 its exposure earned $692 less than the crossover's. The other $190 is cost
efficiency: under a third of the trades, and fewer nights paying swap.

## What this shows

- **Each version stands out in some years.** By year, v1 beats 95% of shifts in 2023 and 2025 on gold, and in 2022 on the
  mirror. In the other nine of the twelve it does not.
- **Mirrored 2022 is the most interesting case.** Gold ended 2022 only $6 down, after rising to $2,070 in March and falling
  to $1,616 in September. A flat year leaves no drift to ride, so mirrored v1's $291 gross that year is nearly all
  timing ($289). It timed the falls within 2022 far better than v1 timed the rises: the 97th percentile against
  the 72nd.
- **The mirror tests the gates, not the signal.** The ungated crossover is long whenever its fast average is above the slow
  one: 51.8% of the time on gold in 2020–22 and 48.1% on the mirror. So on the mirror it is long almost exactly when it was
  flat on gold. Holding the complement against reversed moves gives about the same timing, and its yearly percentiles move
  by at most 5 points. v1 is flat about 80% of the time, so its mirror is not its complement.
- **The gates add timing in four of the six mirrored years.** For 2020–22 their increment ranks 97.0, higher than on gold.
  For 2023–25 it ranks 34.2, and in 2025 only 3.7. There the gates kept v1 out of moves the plain crossover
  timed well. On gold the increment was above the median in all six years.
- **v1 trades less on the mirror.** It is long 17.8% and 15.0% of the time, against 22.3% and 26.4% on gold.
- **It still makes money in 2020–22.** It nets $330 while mirrored gold falls $253. In 2023–25 it loses
  $357. It beats a passive holding of its average ounces in both periods, the second time by only $13.
- **The dollar totals can mislead here.** Mirrored 2023–25 ends at $773, against gold's $4,319. A move in dollars per
  ounce scales with the price, so with fixed lots the expensive years weigh more in the period total. On gold that is
  2025; on the mirror 2025 is the cheapest year. That is the likely reason the crossover's 2023–25 total falls from
  94.5 to 78.6 while its years barely move, but the weighting's share was not isolated. The yearly percentiles
  are the fairer comparison.

The research proposal said timing is real if v1 beats 95% of shifts in both periods and its mirrored timing is
positive. It said timing is not real if v1 is below the 80th percentile in both and its mirrored timing is zero or
negative. Mirrored timing is positive in both periods ($561 and $143), but neither version beats 95% in both.
Neither condition holds, so the result is mixed. v1's timing is exceptional in some years in each direction (2023
and 2025 on gold, 2022 on the mirror) and ordinary in the rest. That is not an edge shown to transfer.

## Limitations

- **Not new data.** The mirror is the same price paths, calendar and volatility, upside down. The mirror was never scored
  during tuning, so it is less contaminated than gold itself. But the rules were chosen on these same paths, and
  anything tuned to their volatility or time of day carries over.
- **Not an exact mirror.** P0²/P stretches moves below P0 and compresses them above it. The EMAs and ATR of the mirrored
  prices are not mirror images of gold's, so mirrored v1 is only close to v1 trading gold's falls short.
- **The calendar rules stay.** June is still blocked and FOMC windows are still flat. June was picked because it lost money
  on gold, so on the mirror the block may remove gains. That is part of what is tested.
- **Costs are gold's.** The spread stays $0.08 per ounce, so it costs more relative to the price: 0.58 bp of the
  mirrored 2023–25 price against 0.31 bp of gold's. Swap is charged as on a long and falls with the price; a real
  short would pay or earn a different swap. Timing is gross, so none of this affects it.
- **The shift caveats still apply.** Shifts that look ahead, calendar disruption, circular boundaries and many comparisons
  affect these percentiles as described in the [shifted timing report](v1_shifted_timing.md).

## Reproduction

Code: `78ad113` plus `--mirror`, committed with this report. Prices `70519237b93a` (fingerprinted before mirroring),
config `fa59ab3aa307`, calendar and rates `ab886828771b`. Holdouts were not run.

```
quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v1.yaml --shifts 10000 --seed 42 --format text
quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v1.yaml --mirror --shifts 10000 --seed 42 --format text
```
