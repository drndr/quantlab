# Can a slower crossover replace the 5m crossover and its gates?

19 December 2026 · Phase C · XAUUSD · 1 oz · tuning periods only · [Phase A/B](core_filters.md) ·
[Phase B2](core_conditional.md) · [Phase B3](core_delay.md)

**Inconclusive, so the slower family does not qualify. Only 12× meets all four conditions; its neighbours 6× and 24×
do not. Slowing the crossover cuts trades almost in proportion, from 1,180 to 48 in 2020–22, and saves $110 to
$170 of commission and spread in each period. In 2020–22, 3× to 12× also time gold better, and 3× and 6× make
+35% and +37% against −11%. In 2023–25, though, every slower setting times worse than 1×, net return and Sharpe
barely move until 12×, and all but 12× still draw down more than 20%. What holds in both periods is the saving on
costs, not better timing.**

![Net return, maximum drawdown, Sharpe and trades against the multiplier, both periods](core_timescale.svg)

## Rules fixed before any run

Written on 19 December 2026 at 10:37, before any backtest for this study. Tuning periods only: 2020–22 and 2023–25.
No holdouts. No change to Python source, the CLI, `current.yaml` or the stamps. No candidates are added and no
parameters tuned after seeing results.

**What was known before.**

- Phase B: at 1 oz the EMA 30/110 crossover trades about 1,150 times in each period. In 2020–22 its commission,
  spread and swap ($226) exceed its gross ($111); it returns −11.46% (−46.36%), against +163.00% (−37.43%) in
  2023–25.
- Phases B2 and B3: within crossover longs, later bars earned more. An exposure-matched blend of the 6h and 12h
  entry delays gets 75% and 53% of the core filters' selection.
- February's EMA searches varied fast 25–35 and slow 80–110, inside gated pipelines. As far as the archive shows,
  none of the slower settings below was tried.

So the hypothesis comes from these years, and this study is not independent evidence.

**Hypothesis.** EMA 30/110 on 5m closes is too sensitive once costs are paid. A slower crossover with the same
30:110 ratio trades less and, without any filters, earns more per unit of risk. Against it: a slower crossover also
exits later, gives back more of each move, and may draw down more.

**Candidates.** The same ratio, with only the timescale multiplied. Every signal still updates on 5m closes. Spans
are in trading hours at 12 five-minute bars an hour.

| Multiplier | Fast EMA | Slow EMA | Fast span | Slow span |
|---|---:|---:|---:|---:|
| 1× | 30 | 110 | 2.5h | 9.2h |
| 3× | 90 | 330 | 7.5h | 27.5h |
| 6× | 180 | 660 | 15h | 55h |
| 12× | 360 | 1320 | 30h | 110h |
| 24× | 720 | 2640 | 60h | 220h |

Each runs at 1 oz with the configured costs. The pipeline is the no-op `time_filter` gate with no top-level
`time_filter`: no active gates, no time filter and no sizing. The 1× candidate is the original crossover.

**Comparators,** with the same warm-up and cost scenarios: the original crossover (the 1× candidate); the core
filters, `ema_sep` and `nochop` at v1's settings as in [`core.yaml`](../../src/quantlab/configs/studies/core.yaml);
and B3's 6h and 12h entry delays (`churn` with `min_on_bars` 73 and 145).

**Warm-up:** 90 calendar days for every run. For 2020–22 this reads October to December 2019 prices, inside the
2019 holdout, to start the indicators only. Nothing trades or is measured there.

**Cost scenarios:** the configured costs ($0.04/oz spread per side, `spread_per_lot: 4`), +$0.10/oz slippage per
side (`spread_per_lot: 14`) and +$0.20/oz per side (`spread_per_lot: 24`). Commission and swap are unchanged.

**Checks, done before the results are read:**

- *Warm-up:* 24× with 60 days against 90 days. Positions are stable if they are identical on every evaluation bar.
  If not, the differing bars and the net difference are reported, and 24×'s results carry that caveat.
- *Reproduction:* 1× with the original 21 days must reproduce Phase B's crossover to the cent:
  `--baseline ma_crossover` on `core.yaml` and the "MA crossover" rows of
  [`raw/core_timing.json`](raw/core_timing.json). 1× at 90 days against 21 days is reported.

**Decision rule.** The slower family qualifies for further independent investigation if at least two adjacent
slower multipliers (3× and 6×, 6× and 12×, or 12× and 24×) each meet all four conditions. "1×" means the 1×
candidate with the same 90-day warm-up and costs.

1. Net return above zero in both periods at +$0.10/oz slippage per side.
2. Maximum drawdown smaller than 1×'s in both periods, at configured costs.
3. Sharpe higher than 1×'s in both periods, at configured costs.
4. Maximum drawdown no worse than −20% in 2023–25, at configured costs.

| Outcome | When |
|---|---|
| **Qualifies** | Two or more adjacent slower multipliers meet all four |
| **Inconclusive** | Some slower multipliers meet all four, but no two adjacent ones |
| **Does not qualify** | No slower multiplier meets all four |

**Falsification.** The hypothesis is not supported on these years unless the family qualifies. Conditions 1 and 3
test the claims on costs and on risk-adjusted return; 2 and 4 test the risk of slower exits.

**Decision this can change: whether a slower crossover gets further independent investigation as a replacement
for the 5m crossover and its gates.** If it does not qualify, work continues on the 5m crossover, with the core
filters and a fixed delay as candidates for the risk decision. Either way the shape across multipliers is
described, no multiplier is picked as the best, nothing is adopted, and `current.yaml` stays v1.

**Context only.** These decide nothing:

- profitable years, trades, average holding time and time long;
- slippage resilience: net at the three cost scenarios and the break-even slippage per side;
- the comparators' figures;
- each run's annual circular-shift percentile of timing (`--shifts 10000 --seed 42`), as descriptive evidence;
- each run's net change from 1×, split into four parts that add up exactly, from `quantlab-rnd timing` at
  configured costs:

  Net − Net(1×) = Δ exposure P&L + Δ timing P&L + commission and spread saved + swap saved

  Exposure P&L is the average oz times gold's price change; timing is the rest of the gross.

**Method.** Two sweeps with `--per-period` give return, drawdown and Sharpe at the three cost scenarios, one for
the multipliers and one for the core filters and the delays, reusing the prepared data. `quantlab-rnd timing`
gives the split, trades, time long, years and shift percentiles at configured costs, one run per config. The
checks and holding times use the Python APIs.

## Checks

- **Warm-up.** 24× with 60 days and with 90 days holds the same position on every evaluation bar of both periods,
  and nets the same to the cent. So 90 days is enough for the slowest candidate.
- **Reproduction.** 1× with the original 21 days nets −$114.61 and $1,629.98. That matches
  `--baseline ma_crossover` on `core.yaml` and Phase B's saved crossover rows to the cent, with identical equity.
  1× at 90 days holds the same positions as at 21 days. The comparators' timing results at 90 days are identical
  to Phase B's and B3's.
- The sweeps' returns at configured costs match each timing run's net to the cent. At 1 oz, net is exactly linear
  in slippage: the +$0.20 results equal those at configured costs minus twice the +$0.10 loss.

## Results

| 1 oz, configured costs | 2020–22 | 2023–25 | Sharpe | Trades | Time long | Average holding | Profitable years |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1× (the original crossover) | −11.46% (−46.36%) | +163.00% (−37.43%) | −0.08 / 1.27 | 1,180 / 1,113 | 52% / 55% | 8h / 9h | 3 of 6 |
| 3× | +35.18% (−22.52%) | +147.77% (−29.07%) | 0.64 / 1.26 | 372 / 378 | 53% / 57% | 25h / 26h | 4 of 6 |
| 6× | +37.36% (−21.24%) | +162.87% (−28.40%) | 0.69 / 1.27 | 197 / 179 | 53% / 58% | 48h / 57h | 4 of 6 |
| 12× | +17.41% (−24.19%) | +173.39% (−18.35%) | 0.36 / 1.44 | 95 / 86 | 55% / 60% | 103h / 123h | 6 of 6 |
| 24× | −2.75% (−37.53%) | +126.40% (−27.57%) | 0.07 / 1.08 | 48 / 42 | 57% / 63% | 209h / 266h | 4 of 6 |
| Core filters | +20.15% (−10.39%) | +159.92% (−15.36%) | 0.53 / 1.78 | 492 / 510 | 24% / 28% | 9h / 10h | 6 of 6 |
| Delay 6h | +14.45% (−14.15%) | +129.70% (−24.07%) | 0.39 / 1.38 | 491 / 522 | 26% / 30% | 10h / 10h | 5 of 6 |
| Delay 12h | +13.49% (−11.01%) | +75.86% (−15.30%) | 0.46 / 1.16 | 278 / 290 | 14% / 16% | 9h / 10h | 3 of 6 |

Return (maximum drawdown). Sharpe, trades, time long and average holding are 2020–22 / 2023–25. Holding is the
mean time in a trade, in trading hours. 12×'s six profitable years include 2021 and 2022 at +$0.44 and +$1.45.

## Decision rule

| Slower multiplier | 1. Net at +$0.10 | 2. Drawdown vs 1× | 3. Sharpe vs 1× | 4. 2023–25 drawdown | All four |
|---|---|---|---|---|---|
| 3× | yes: +27.75% / +140.21% | yes: −22.52% / −29.07% | **no**: 0.644 / 1.263 | **no**: −29.07% | no |
| 6× | yes: +33.43% / +159.29% | yes: −21.24% / −28.40% | **no**: 0.692 / 1.268 | **no**: −28.40% | no |
| 12× | yes: +15.52% / +171.67% | yes: −24.19% / −18.35% | yes: 0.356 / 1.443 | yes: −18.35% | **yes** |
| 24× | **no**: −3.70% / +125.56% | yes: −37.53% / −27.57% | **no**: 0.068 / 1.081 | **no**: −27.57% | no |
| 1× for reference | −35.05% / +140.74% | −46.36% / −37.43% | −0.083 / 1.274 | −37.43% | |

Values are 2020–22 / 2023–25. Only 12× meets all four, and neither neighbour does. **By the rule fixed
beforehand the outcome is inconclusive, and the slower family does not qualify for further independent
investigation.** No multiplier is picked and nothing is adopted. Work continues on the 5m crossover, with the core
filters and a fixed delay as the risk candidates, and `current.yaml` stays v1.

## The shape across multipliers

- **Trades fall almost in proportion.** 3× trades a third as often as 1× and 24× about a twenty-fifth. The average
  trade lasts 8 and 9 trading hours at 1×, and 209 and 266 at 24×: 13 and 17 calendar days.
- **Time long rises a little,** from 52% to 57% in 2020–22 and from 55% to 63% in 2023–25. A slower crossover is
  long through more of a rising market.
- **2020–22 improves most at 3× and 6×, then fades.** Net return peaks at +37% and Sharpe at 0.69. By 24× both are
  back near zero.
- **2023–25 hardly moves until 12×.** Net return is +148% to +173% from 1× to 12×, and Sharpe 1.26 to 1.27 until
  12×'s 1.44. 24× is lower on both.
- **Drawdowns fall but stay large.** Every slower setting draws down less than 1×'s −46% and −37%, but only 12×
  stays within 20% in 2023–25, at −18.35%. Its neighbours are at −28.40% and −27.57%.

12× passes as an isolated point: just inside the drawdown cap in 2023–25, with almost nothing made in 2021 and 2022.
The rule treats an isolated pass as inconclusive because a lone pass on a curve of five points may be noise.

## Where the change from 1× comes from

The net change from 1× splits exactly into four parts, from the timing runs at configured costs:

| Change from 1×, USD | Period | Net | = Δ exposure | + Δ timing | + commission and spread saved | + swap saved |
|---|---|---:|---:|---:|---:|---:|
| 3× | 2020–22 | +$466 | +$3 | +$345 | +$121 | −$3 |
|  | 2023–25 | −$152 | +$33 | −$277 | +$110 | −$18 |
| 6× | 2020–22 | +$488 | +$4 | +$339 | +$147 | −$2 |
|  | 2023–25 | −$1 | +$65 | −$172 | +$140 | −$34 |
| 12× | 2020–22 | +$289 | +$10 | +$120 | +$163 | −$5 |
|  | 2023–25 | +$104 | +$112 | −$118 | +$154 | −$44 |
| 24× | 2020–22 | +$87 | +$15 | −$91 | +$170 | −$7 |
|  | 2023–25 | −$366 | +$194 | −$661 | +$161 | −$59 |
| Core filters | 2020–22 | +$316 | −$84 | +$272 | +$103 | +$24 |
|  | 2023–25 | −$31 | −$667 | +$453 | +$90 | +$92 |
| Delay 6h | 2020–22 | +$259 | −$77 | +$215 | +$103 | +$18 |
|  | 2023–25 | −$333 | −$635 | +$124 | +$89 | +$89 |
| Delay 12h | 2020–22 | +$249 | −$115 | +$193 | +$135 | +$37 |
|  | 2023–25 | −$871 | −$969 | −$192 | +$123 | +$166 |

For reference, 1× nets −$115 and +$1,630: exposure +$157 and +$1,376, timing −$46 and +$658, commission and spread
$177 and $167, swap $49 and $237.

- **Costs are the one consistent gain.** Every slower setting saves $110 to $170 of commission and spread in each
  period. Their slightly larger exposure pays a little more swap, $2 to $59.
- **Timing changes sign between the periods.** At 3× and 6×, better timing makes most of the 2020–22 gain, $345
  and $339. In 2023–25 every slower setting times worse than 1×, by $118 to $661. 1×'s 2023–25 timing ($658) is
  the best of the family, and its 2020–22 timing (−$46) among the worst.
- **Exposure adds little in 2020–22** ($3 to $15), and $33 to $194 in 2023–25, most at 24×. There, being long
  through more of a strong rally makes up some of the timing lost.
- **The comparators work the other way round.** They hold half as much or less, so they give up exposure, and
  mostly gain on timing and costs.

**Against circular shifts** (annual, 10,000, seed 42), descriptive only:

| Annual shift percentile of timing | 2020–22 | 2023–25 |
|---|---:|---:|
| 1× (the original crossover) | 41.9 | 94.5 |
| 3× | 86.3 | 81.3 |
| 6× | 83.2 | 86.0 |
| 12× | 60.2 | 87.5 |
| 24× | 24.9 | 34.8 |
| Core filters (gate increment 88.2 / 88.9) | 83.1 | 99.1 |
| Delay 6h (gate increment 83.5 / 62.3) | 76.3 | 97.2 |
| Delay 12h (gate increment 78.9 / 29.6) | 78.3 | 91.2 |

No slower setting reaches the 95th percentile in either period. 3× and 6× rank higher than 1× in 2020–22 and lower
in 2023–25, as their timing in dollars does. 24×'s timing is unremarkable in both. With 42 to 95 trades a period at
12× and 24×, the shifts compare few long blocks, which makes these ranks coarser still.

## Slippage

| Return | 2020–22: configured | +$0.10 | +$0.20 | Break-even | 2023–25: configured | +$0.10 | +$0.20 | Break-even |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× (the original crossover) | −11.46% | −35.05% | −58.64% | loses | +163.00% | +140.74% | +118.48% | $0.73 |
| 3× | +35.18% | +27.75% | +20.32% | $0.47 | +147.77% | +140.21% | +132.65% | $1.95 |
| 6× | +37.36% | +33.43% | +29.50% | $0.95 | +162.87% | +159.29% | +155.71% | $4.55 |
| 12× | +17.41% | +15.52% | +13.63% | $0.92 | +173.39% | +171.67% | +169.95% | $10.08 |
| 24× | −2.75% | −3.70% | −4.65% | loses | +126.40% | +125.56% | +124.72% | $15.05 |
| Core filters | +20.15% | +10.32% | +0.49% | $0.20 | +159.92% | +149.72% | +139.52% | $1.57 |
| Delay 6h | +14.45% | +4.63% | −5.19% | $0.15 | +129.70% | +119.26% | +108.82% | $1.24 |
| Delay 12h | +13.49% | +7.93% | +2.37% | $0.24 | +75.86% | +70.06% | +64.26% | $1.31 |

Slippage is added per side, on top of the configured $0.04/oz. Break-even is the extra slippage per side, in $/oz,
at which the period's net reaches zero, found from the linear relation above. "Loses" means it loses at
configured costs. Slower settings are far less sensitive to execution: at +$0.20 per side, 6× still makes +29.50%
in 2020–22, where the core filters make +0.49%.

## By year

| Net by year, USD | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| 1× (the original crossover) | $107 | −$172 | −$50 | −$72 | $268 | $1,433 |
| 3× | $413 | −$17 | −$43 | $13 | $405 | $1,059 |
| 6× | $411 | −$25 | −$13 | $55 | $173 | $1,401 |
| 12× | $172 | $0 | $1 | $192 | $333 | $1,209 |
| 24× | −$20 | −$25 | $18 | $170 | $177 | $918 |
| Core filters | $175 | $8 | $18 | $91 | $239 | $1,269 |
| Delay 6h | $136 | $5 | $3 | −$100 | $275 | $1,122 |
| Delay 12h | $200 | −$12 | −$52 | −$100 | $90 | $769 |

Much of 3× and 6×'s 2020–22 advantage is 2020 alone: $413 and $411 against 1×'s $107. In 2021 and 2022 they
still lose, only less.

## 12× against the core filters, 2023–25

12× is the only multiplier that passed. In 2023–25 it nets more than the core filters, but by a different route:

| 2023–25, USD | 12× | Core filters | 12× − core |
|---|---:|---:|---:|
| Net | $1,734 | $1,599 | +$135 |
| Exposure P&L | $1,487 | $709 | +$778 |
| Timing P&L | $540 | $1,111 | −$571 |
| Commission and spread | $13 | $77 | −$64 |
| Swap | $280 | $145 | +$136 |
| Total costs | $293 | $221 | +$72 |
| Trades | 86 | 510 | |
| Time long | 60% | 28% | |
| Maximum drawdown | −18.35% | −15.36% | |
| Sharpe | 1.44 | 1.78 | |

The net difference is exposure minus timing minus the extra costs: +$778 − $571 + $64 − $136 = +$135.

- **12× wins on exposure.** It is long 60% of the time against 28%, in a period when gold rose strongly.
- **The core times better,** by $571.
- **12× pays more in total despite trading far less.** It makes 86 trades against 510, so it saves $64 of
  commission and spread. But it holds about twice as much overnight, and its swap is $136 higher. Its total costs
  are $293 against the core's $221. Overnight financing, not trading, is the larger cost for a slow signal.
- **The core has the lower drawdown and the higher Sharpe.**

## What this means

- **The hypothesis holds on costs, not on risk.** A slower crossover does trade far less and is far more robust to
  slippage. But its risk-adjusted return improves only in 2020–22. In 2023–25, the period that weighs more, only
  12× improves it.
- **Better 2020–22 timing doesn't carry over.** If slowing down captured trends better, timing should improve in
  both periods. It improves in one and worsens in the other, which looks more like the periods' different paths
  than a property of the slower rule.
- **Slower exits may cost more giveback, but this study can't show it.** Trades last days instead of hours, and
  drawdowns stay at 21% to 38% for most settings. A slower crossover changes entries as well as exits, though, so
  more profit given back at the exit remains a hypothesis: no trade's peak-to-exit giveback was measured. What is
  measured is that positions stay open through more rollovers and weekends, so swap rises and the account carries
  weekend gaps more often. With 42 to 95 trades a period at 12× and 24×, a few trades decide each result.
- **The core filters remain the better risk profile.** They have the smallest drawdown in 2020–22 (−10.39%), the
  second smallest in 2023–25 (−15.36%, just behind the 12h delay's −15.30%), and the highest 2023–25 Sharpe (1.78),
  at half the exposure. Their weakness is execution: with about 500 trades a period, at +$0.20 slippage per side
  their 2020–22 return falls to +0.49%. That is where a slower signal looks strongest, and it is worth keeping in
  mind for the open question on real slippage. Total costs are another matter: 12× pays more than the core in
  2023–25, because of swap.

## Limitations

- **The same years.** The hypothesis came from Phases B to B3 on these years, and 1×'s 30/110 was chosen on them
  in February. The slower settings were not tuned, but the ratio was kept from that choice.
- **Few trades at the slow end:** 95 and 86 at 12×, 48 and 42 at 24×.
- **One cost model.** Slippage is a flat amount per side, and spread doesn't widen in fast markets. Weekend gaps
  are in the price data, but fills are always at the next 5m close.
- **The warm-up reads holdout prices.** For 2020–22, October to December 2019 prices start the indicators. Nothing
  trades or is measured there.
- **Sharpe** is annualised with 252 days on about 310 daily values a year, so it reads about 10% low for every run
  alike.

## Reproduction

Code `d0bd50b` plus this study's configs. Calendar and rates `ab886828771b`. Data fingerprints: `f63201da588d` for
the runs that load only 5m prices (the five multipliers and both delays), `bacde4986eb5` for the core filters (5m
and 15m), and `81dcf9ba0b97` for the comparators' sweep (both loads together). The loader flagged nine missing
weekdays (possible closures) and seven intraday gaps. One of the gaps, 18 October 2022 at 15:30, falls in the
2023–25 warm-up. Holdouts were not run.

Configs in [`configs/studies/`](../../src/quantlab/configs/studies/): `core_timescale_1x` `e7c4bab3eada`, `_3x`
`a204cfa673cf`, `_6x` `2ebfca8fbba9`, `_12x` `481bbf137131`, `_24x` `03828c5a3b4f`, `_filters` `128b1728a7f2`,
`_delay_6h` `bf85a020264e`, `_delay_12h` `48f35645ff46`. Sweeps:
[`core_timescale.yaml`](../../src/quantlab/configs/sweeps/core_timescale.yaml) and
[`core_timescale_comparators.yaml`](../../src/quantlab/configs/sweeps/core_timescale_comparators.yaml).

Raw results in [`raw/`](raw/): `core_timescale_sweep.json`, `core_timescale_comparators_sweep.json`, and
`core_timescale_<name>_timing.json` for each config.

```
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/core_timescale.yaml --per-period --format json
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/core_timescale_comparators.yaml --per-period --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_timescale_1x.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_timescale_3x.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_timescale_6x.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_timescale_12x.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_timescale_24x.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_timescale_filters.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_timescale_delay_6h.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_timescale_delay_12h.yaml --shifts 10000 --seed 42 --format json
```

Save each output under the raw file's name. The split from 1× is the difference of each timing run's
`exposure_pnl`, `timing_pnl`, `commission` + `spread` and `swap` from 1×'s, over the period. Break-even is
0.10 × R₀ / (R₀ − R₀.₁₀), with R the sweep's return at configured costs and at +$0.10. Trades, time long and
profitable years come from the timing runs, at configured costs.

<details>
<summary>The warm-up and reproduction checks, and the holding times</summary>

Uses private helpers in `rnd.py`, as on `d0bd50b`.

```python
import json
from pathlib import Path

import numpy as np
from quantlab import rnd
from quantlab.baselines import run_baseline
from quantlab.engine.trades import extract_trade_log
from quantlab.pipeline import data_spec, run_config_periods

S = "src/quantlab/configs/studies"
load = lambda n: rnd._load_config(f"{S}/{n}.yaml")
cfg24, cfg1, core = load("core_timescale_24x"), load("core_timescale_1x"), load("core")
periods = rnd._tuning_periods(cfg1, with_holdout=[])

# Warm-up: 24x with 60 and 90 days.
r90 = run_config_periods(cfg24, prepared=rnd.prepare_periods(cfg24, periods))
r60 = run_config_periods(cfg24, prepared=rnd.prepare_periods(cfg24, periods, warmup_days=60))
for name in r90:
    assert r90[name].index.equals(r60[name].index)
    print("24x", name, "bars differing:", int((r90[name].contract_units != r60[name].contract_units).sum()))

# Reproduction: 1x with 21 days against Phase B's crossover.
r21 = run_config_periods(cfg1, prepared=rnd.prepare_periods(cfg1, periods, warmup_days=21))
base = run_baseline("ma_crossover", core, prepared=rnd.prepare_periods(core, periods))
saved = json.loads(Path("reports/research/raw/core_timing.json").read_text())
for name in r21:
    net = r21[name].equity.iloc[-1] - 1000
    ref = saved["periods"][name]["windows"]["total"]["MA crossover"]["net_pnl"]
    assert np.array_equal(r21[name].equity.to_numpy(), base[name].equity.to_numpy()) and abs(net - ref) < 0.005
    print("1x, 21 days", name, round(net, 2))

# Holding times at configured costs, reusing prepared data.
cache = {}
for n in ["1x", "3x", "6x", "12x", "24x", "filters", "delay_6h", "delay_12h"]:
    cfg = load(f"core_timescale_{n}")
    spec = data_spec(cfg, periods)
    if spec not in cache:  # load each kind of data once
        cache[spec] = rnd.prepare_periods(cfg, periods)
    for name, bt in run_config_periods(cfg, prepared=cache[spec]).items():
        hours = extract_trade_log(bt)["bars"] * 5 / 60
        print(n, name, "trades", len(hours), "mean holding", round(hours.mean(), 1), "h")
```

</details>

<details>
<summary>The figure, from the saved results (standard library only)</summary>

Writes [`core_timescale.svg`](core_timescale.svg).

```python
"""Phase C figure: net return, drawdown, Sharpe and trades against the timescale multiplier (stdlib only)."""
import json
import math
from pathlib import Path

raw = Path("reports/research/raw")
mult = [1, 3, 6, 12, 24]
fast = {30: 1, 90: 3, 180: 6, 360: 12, 720: 24}
periods = {"2020-2022": ("2020–22", "#257de0"), "2023-2025": ("2023–25", "#f47230")}
sweep = json.loads((raw / "core_timescale_sweep.json").read_text())
data = {k: {p: {} for p in periods} for k in ("ret", "dd", "sharpe", "trades")}
for row in sweep["topk"]:
    if row["costs.spread_per_lot"] != 4.0:
        continue
    m = fast[row["trend"]["fast"]]
    for r in row["by_period"]:
        data["ret"][r["period"]][m] = r["pnl_percent"]
        data["dd"][r["period"]][m] = r["maxdd_percent"]
        data["sharpe"][r["period"]][m] = r["sharpe"]
for m in mult:
    t = json.loads((raw / f"core_timescale_{m}x_timing.json").read_text())
    for p in periods:
        data["trades"][p][m] = t["periods"][p]["windows"]["total"]["strategy"]["trades"]

INK, INK2, GRID, AXIS, BG = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
W, H = 760, 560
PW, PH = 268, 160  # plot area of each panel
panels = [("ret", "Net return, %", 0, 0), ("dd", "Maximum drawdown, %", 1, 0),
          ("sharpe", "Sharpe", 0, 1), ("trades", "Trades", 1, 1)]


def nice_ticks(lo, hi, n=4):
    span = hi - lo
    raw_step = span / n
    mag = 10 ** math.floor(math.log10(raw_step))
    step = min((s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw_step))
    start = math.floor(lo / step) * step
    ticks = []
    v = start
    while v <= hi + step * 1e-9 + step:
        ticks.append(round(v, 10))
        if v >= hi:
            break
        v += step
    return ticks


def fmt(v, step):
    return (f"{v:,.0f}" if step >= 1 else f"{v:.1f}").replace("-", "−")


out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       'font-family="system-ui, -apple-system, \'Segoe UI\', sans-serif" font-size="11">',
       f'<rect width="{W}" height="{H}" fill="{BG}"/>',
       f'<text x="24" y="28" font-size="14" font-weight="600" fill="{INK}">EMA crossover at 1×–24× the 30/110 timescale</text>',
       f'<text x="24" y="46" font-size="12" fill="{INK2}">1 oz, configured costs, 90 days of warm-up, no gates. '
       'Tuning periods only.</text>']
lx = 24
for p, (label, color) in periods.items():  # legend: line key + text in ink
    out.append(f'<line x1="{lx}" y1="66" x2="{lx + 18}" y2="66" stroke="{color}" stroke-width="2" stroke-linecap="round"/>')
    out.append(f'<circle cx="{lx + 9}" cy="66" r="4" fill="{color}" stroke="{BG}" stroke-width="2"/>')
    out.append(f'<text x="{lx + 24}" y="70" font-size="12" fill="{INK}">{label}</text>')
    lx += 90

for key, title, col, row in panels:
    ox, oy = 64 + col * (PW + 100), 104 + row * (PH + 80)
    vals = [v for p in periods for v in data[key][p].values()]
    lo, hi = min(vals), max(vals)
    if key in ("ret", "sharpe", "trades"):
        lo = min(lo, 0)
    if key == "dd":
        lo, hi = min(lo, -20), 0
    ticks = nice_ticks(lo, hi)
    y0, y1 = ticks[0], ticks[-1]

    def X(m):
        return ox + PW * math.log(m) / math.log(24)

    def Y(v):
        return oy + PH - PH * (v - y0) / (y1 - y0)

    out.append(f'<text x="{ox}" y="{oy - 14}" font-size="12" font-weight="600" fill="{INK}">{title}</text>')
    for t in ticks:
        y = Y(t)
        out.append(f'<line x1="{ox}" y1="{y:.1f}" x2="{ox + PW}" y2="{y:.1f}" stroke="{AXIS if t == 0 else GRID}" stroke-width="1"/>')
        out.append(f'<text x="{ox - 8}" y="{y + 4:.1f}" text-anchor="end" fill="{INK2}" style="font-variant-numeric: tabular-nums">{fmt(t, ticks[1] - ticks[0])}</text>')
    for m in mult:
        out.append(f'<text x="{X(m):.1f}" y="{oy + PH + 18}" text-anchor="middle" fill="{INK2}">{m}×</text>')
    if key == "dd":  # condition 4: no worse than -20% in 2023-25
        y = Y(-20)
        out.append(f'<line x1="{ox}" y1="{y:.1f}" x2="{ox + PW}" y2="{y:.1f}" stroke="{INK2}" stroke-width="1.5" stroke-dasharray="6 4"/>')
        out.append(f'<text x="{ox + PW + 6}" y="{y + 4:.1f}" fill="{INK2}">−20%</text>')
    ends = []
    for p, (label, color) in periods.items():
        pts = [(X(m), Y(data[key][p][m])) for m in mult]
        out.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{color}" '
                   'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        for x, y in pts:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}" stroke="{BG}" stroke-width="2"/>')
        ends.append([pts[-1][1], label])
    ends.sort()
    if ends[1][0] - ends[0][0] < 13:  # keep the two end labels apart
        mid = (ends[0][0] + ends[1][0]) / 2
        ends[0][0], ends[1][0] = mid - 6.5, mid + 6.5
    for y, label in ends:
        out.append(f'<text x="{ox + PW + 8}" y="{y + 4:.1f}" fill="{INK2}">{label}</text>')

out.append(f'<text x="24" y="{H - 14}" font-size="11" fill="{INK2}">Multiplier of both EMA lengths (log scale). '
           'Dashed: condition 4 of the decision rule.</text>')
out.append("</svg>")
Path("reports/research/core_timescale.svg").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("written")
```

</details>
