# Can a fixed entry delay do what the core filters do?

18 December 2026 · Phase B3 · XAUUSD · 1 oz · tuning periods only · [Phase A/B](core_filters.md) ·
[Phase B2](core_conditional.md)

**Mostly, but not entirely. An exposure-matched blend of the 6h and 12h delays earns 75% of the core filters'
gross selection in 2020–22 and 53% in 2023–25. Estimated the same way, it trades about as often and saves about as
much on costs. The filters still earn $61 and $360 more gross, and more in 5 of the 6 years. By the rule fixed
beforehand they add beyond a delay, so both the filters and a fixed delay stay candidates for the later risk
decision. The 2020–22 margin is small, there is no noise yardstick for it, and the filters' settings were chosen on
these years while the delays were not.**

## Rules fixed before any run

Written on 18 December 2026 at 14:10, before any run of the delay configs. Tuning periods only. No holdouts, no
parameter changes, no stamps and no change to `current.yaml`.

**What was known before.** Phase B found that the core filters together (`ema_sep` and `nochop`) select: their
gross selection S is +$248 and +$772, and positive in all six years. Phase B2 found that they mostly keep the later
bars of crossover longs. In 2023–25 the crossover's gross per bar also rises with time since entry. B2's
time-since-entry buckets (0–11, 12–35, 36–71, 72–143 and 144+ bars) put $135 and $280 of that selection down to
time in trade. The delays below were given by the request and equal B2's bucket edges. So this is a follow-up on
the same years, motivated by them. It tests a mechanism; it is not independent evidence.

**Variants.** EMA 30/110 crossover on 5m closes, 1 oz, configured costs, v1's periods and warm-up. No time filter,
no sizing gate, no shock exit.

| Variant | Config | Gate |
|---|---|---|
| Crossover alone | the "MA crossover" row of each timing run | none |
| Core (both filters) | [`core.yaml`](../../src/quantlab/configs/studies/core.yaml) | `ema_sep`, `nochop` at v1's settings |
| Delay 1h | [`core_delay_1h.yaml`](../../src/quantlab/configs/studies/core_delay_1h.yaml) | `churn`, `min_on_bars: 13` |
| Delay 3h | [`core_delay_3h.yaml`](../../src/quantlab/configs/studies/core_delay_3h.yaml) | `churn`, `min_on_bars: 37` |
| Delay 6h | [`core_delay_6h.yaml`](../../src/quantlab/configs/studies/core_delay_6h.yaml) | `churn`, `min_on_bars: 73` |
| Delay 12h | [`core_delay_12h.yaml`](../../src/quantlab/configs/studies/core_delay_12h.yaml) | `churn`, `min_on_bars: 145` |

**The churn gate, checked.** With `min_on_bars: n`, a bar is long only if the crossover has been long for the last
n bars, so the first n − 1 bars of each crossover long are dropped. A long shorter than n bars never trades. Exits
are unchanged. `cooldown_bars: 0` turns the cooldown off. A delay of D five-minute bars is therefore
`min_on_bars: D + 1`, with D = 12, 36, 72 and 144 for 1, 3, 6 and 12 trading hours. Bars are counted, not clock
time, so market closures don't count towards the delay. The gate sees the warm-up, so a long already open at a
period's start keeps its age. Like the filters, each delay holds a subset of the crossover's bars, and a longer delay
holds a subset of a shorter one's. Checked after the runs: each delay holds exactly the crossover's intervals
aged D bars or more, using B2's age.

**Measures**, from `quantlab-rnd timing --shifts 10000 --seed 42`, for each period and each year, as in Phase B:

- Share kept, q = a_variant / a_crossover, from average oz.
- **Selection,** S = T_variant − q × T_crossover = G_variant − q × G_crossover: gross beyond keeping the same share
  of crossover bars at random.
- **The delay at the core's exposure.** The crossover is a delay of 0, with q = 1 and S = 0. Delays are nested,
  so q falls as the delay grows. In each window, S\*(q_core) is the linear interpolation in q between the two
  neighbouring delays whose q bracket the core's q. It is what the longer of the two earns plus a random share of
  the bars the shorter one adds. If the core's q is below the 12h delay's, S\* is the 12h delay's S, and the
  window is flagged. The choice depends on exposure only, never on returns, and no single delay is picked.
- **The filters' advantage,** A = S_core − S\*(q_core): the core's gross over the delay holding the same exposure.

**Verdict:**

- **The delay reproduces the filters:** A ≤ 0 in both periods.
- **The filters add beyond a delay:** A > 0 in both periods and in at least 4 of the 6 years.
- **Mixed:** anything else.

**Decision this can change: whether the filters stay a candidate of their own beyond a fixed delay.** The crossover
stays the research baseline either way (Phase B2), and v1 stays in `current.yaml`. The filters are open only as a
risk control, to be decided later with drawdown.

1. If the filters add beyond a delay, both the filters and a fixed delay go forward as candidates for that later
   decision.
2. Otherwise, only a fixed delay goes forward. The simpler rule, with one parameter instead of seven, takes the
   filters' place, and the filters are dropped as a candidate.

No delay length is chosen here.

**Context only.** These decide nothing, but are reported for every variant: net return, maximum drawdown, Sharpe,
time long, trades, commission and spread, swap, profitable years, the net gain over the crossover split into
thinning + selection + costs saved, and each delay's shift rank. Net, costs and trades are also interpolated at the
core's exposure, like S.

## The runs

| 1 oz, configured costs | 2020–22 | 2023–25 | Sharpe | Trades | Time long | Profitable years |
|---|---:|---:|---:|---:|---:|---:|
| Crossover alone | −11.46% (−46.36%) | +163.00% (−37.43%) | −0.08 / 1.27 | 1,180 / 1,113 | 52% / 55% | 3 of 6 |
| Delay 1h | −4.65% (−39.78%) | +161.29% (−32.36%) | 0.00 / 1.33 | 968 / 918 | 46% / 50% | 3 of 6 |
| Delay 3h | +10.79% (−25.60%) | +154.79% (−22.82%) | 0.28 / 1.45 | 709 / 723 | 36% / 40% | 3 of 6 |
| Delay 6h | +14.45% (−14.15%) | +129.70% (−24.07%) | 0.39 / 1.38 | 491 / 522 | 26% / 30% | 5 of 6 |
| Delay 12h | +13.49% (−11.01%) | +75.86% (−15.30%) | 0.46 / 1.16 | 278 / 290 | 14% / 16% | 3 of 6 |
| Core (both filters) | +20.15% (−10.39%) | +159.92% (−15.36%) | 0.53 / 1.78 | 492 / 510 | 24% / 28% | 6 of 6 |

Return (maximum drawdown). Sharpe, trades and time long are 2020–22 / 2023–25. The crossover and core rows are
Phase B's. The core's exposure lies between the 6h and 12h delays in both periods and in every year, close to 6h,
so no window was flagged.

The check of the gate passed with no exceptions. Each delay holds exactly the crossover's intervals aged D bars or
more, and the delays are nested. Age is counted through the warm-up, as the gate counts it. B2's age, which the
rules named, restarts at each period's first bar. It differs only for the long already open at the start of
2023–25. That long was 52 bars old at the start and ran for 146 measured intervals; the 1h, 3h, 6h and 12h delays
held 146, 146, 126 and 54 of them.

## Selection at the same exposure

| USD | 2020–22: share kept q | Selection S | 2023–25: share kept q | Selection S |
|---|---:|---:|---:|---:|
| Delay 1h | 0.88 | +$47 | 0.90 | +$150 |
| Delay 3h | 0.70 | +$174 | 0.73 | +$360 |
| Delay 6h | 0.51 | +$192 | 0.54 | +$427 |
| Delay 12h | 0.27 | +$159 | 0.30 | +$271 |
| **6h–12h blend at the core's exposure** | **0.47** | **+$187** | **0.52** | **+$412** |
| **Core (both filters)** | **0.47** | **+$248** | **0.52** | **+$772** |
| **Filters' advantage A** | | **+$61** | | **+$360** |

S\*, the rules' delay at the core's exposure, is an exposure-matched blend of the 6h and 12h delays, not a single
fixed delay. It weights them 0.83 / 0.17 in 2020–22 and 0.90 / 0.10 in 2023–25, and earns 75% and 53% of the core's
selection. B2's time-since-entry split had put $135 and $280 down to time in trade. The blend gets more, as
expected: it holds only the oldest bars, while the filters' profile is softer and keeps some young bars too.

**The net gain over the crossover**, split as in Phase B (rounded, so a row may be $1 off). For the blend,
thinning and selection are exact; costs saved and net gain are estimates:

| Against the crossover, USD | Period | Thinning | Selection S | Costs saved | Net gain |
|---|---|---:|---:|---:|---:|
| Delay 1h | 2020–22 | −$13 | +$47 | +$34 | +$68 |
| Delay 3h | | −$33 | +$174 | +$81 | +$223 |
| Delay 6h | | −$55 | +$192 | +$121 | +$259 |
| Delay 12h | | −$81 | +$159 | +$172 | +$249 |
| 6h–12h blend (estimate) | | −$59 | +$187 | +$130 | +$258 |
| Core (both filters) | | −$59 | +$248 | +$127 | +$316 |
| Delay 1h | 2023–25 | −$211 | +$150 | +$44 | −$17 |
| Delay 3h | | −$551 | +$360 | +$109 | −$82 |
| Delay 6h | | −$938 | +$427 | +$178 | −$333 |
| Delay 12h | | −$1,433 | +$271 | +$290 | −$871 |
| 6h–12h blend (estimate) | | −$986 | +$412 | +$188 | −$385 |
| Core (both filters) | | −$986 | +$772 | +$183 | −$31 |

Interpolated the same way, the blend's trades and costs are estimates: a blend of bars doesn't trade like either
delay. They come to about 455 and 500 trades, against the core's 492 and 510, and about $96 and $215 in commission,
spread and swap, against $98 and $221. On these estimates, the costs saved are not a benefit of the filters beyond
waiting, and the difference is in gross selection.

## By year

| USD | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| S, delay 1h | +$93 | −$42 | −$5 | +$13 | +$31 | +$91 |
| S, delay 3h | +$189 | −$32 | +$14 | +$41 | +$60 | +$218 |
| S, delay 6h | +$73 | +$88 | +$26 | −$60 | +$135 | +$290 |
| S, delay 12h | +$163 | +$30 | −$41 | −$80 | +$6 | +$267 |
| S, 6h–12h blend | +$83 | +$79 | +$11 | −$62 | +$116 | +$289 |
| S, core | +$118 | +$84 | +$38 | +$132 | +$109 | +$450 |
| **Filters' advantage A** | **+$35** | **+$6** | **+$28** | **+$194** | **−$7** | **+$161** |
| Net, crossover | $107 | −$172 | −$50 | −$72 | $268 | $1,433 |
| Net, delay 1h | $194 | −$192 | −$48 | −$53 | $272 | $1,394 |
| Net, delay 3h | $273 | −$147 | −$18 | −$14 | $257 | $1,306 |
| Net, delay 6h | $136 | $5 | $3 | −$100 | $275 | $1,122 |
| Net, delay 12h | $200 | −$12 | −$52 | −$100 | $90 | $769 |
| Net, 6h–12h blend (estimate) | $143 | $3 | −$10 | −$101 | $248 | $1,110 |
| Net, core | $175 | $8 | $18 | $91 | $239 | $1,269 |

Each year is measured against its own average oz, so the years don't sum to the periods.

**Against circular shifts** (10,000, seed 42), context only. The gate increment is the variant's change to the
crossover's position:

| Annual shift percentile | 2020–22 | 2023–25 |
|---|---:|---:|
| Crossover alone | 41.9 | 94.5 |
| Delay 1h: gate increment | 67.2 | 66.6 |
| Delay 3h: gate increment | 85.0 | 73.1 |
| Delay 6h: gate increment | 83.5 | 62.3 |
| Delay 12h: gate increment | 78.9 | 29.6 |
| Core: gate increment | 88.2 | 88.9 |

## Verdict and decision

| | 2020–22 | 2023–25 | Years with A > 0 | Verdict |
|---|---:|---:|---:|---|
| Filters' advantage A | +$61 | +$360 | 5 of 6 | **The filters add beyond a delay** |

**By the rule fixed beforehand, both the filters and a fixed delay go forward as candidates for the later risk
decision.** No delay length is chosen. The crossover stays the research baseline, and `current.yaml` stays v1.

## What this means

- **Waiting accounts for most of the filters' selection.** At the same exposure, a blend of the 6h and 12h delays,
  which only skip the first hours of each crossover long, gets three quarters of the filters' selection in 2020–22
  and half in 2023–25. By the estimates, it also gets their lower trade count and costs. What was measured is the
  benefit of waiting: on these years, later bars of a crossover long earned more. How often young crossovers
  reverse was not measured.
- **The two rules differ in shape.** A delay holds each crossover long without a break, from D bars to the
  crossover's exit. The filters are checked bar by bar, so they can also exit and re-enter within one crossover
  long. Part of their advantage may come from that, which no delay can do. This study doesn't separate it.
- **What the filters add beyond waiting comes mostly from 2023 and 2025.** In 2020–22 their advantage is $61 over
  three years: +$35, +$6 and +$28. In 2024 it is −$7.
- **There is no noise yardstick for A.** The rule asked only for a sign and a year count. But neighbouring delays
  differ by $100 or more in a single year: in 2020, $73 at 6h and $163 at 12h; in 2023, $41 at 3h and −$60 at 6h.
  Against that, the 2020–22 margin is small.
- **The comparison favours the filters.** Their seven settings were chosen in February on these years. The delay
  lengths were given by the request and never tuned.
- **Even the best delay in hindsight falls short.** The 6h delay has the most selection in both periods, $192 and
  $427 against the core's $248 and $772, while holding a little more. That is a pick made after seeing the results,
  so it is context only.
- **Risk is still open.** At about the core's exposure, the 6h delay's drawdowns are −14.15% and −24.07%, against
  the core's −10.39% and −15.36%. The core is also profitable in all six years; the 6h delay in five, losing $100
  in 2023. These are single paths. The later risk decision should weigh them with evidence these years didn't
  choose, before preferring the filters' extra settings to a delay.

## Reproduction

Code `7a89c7b` plus this study's configs. Prices `70519237b93a`, calendar and rates `ab886828771b`. The delay runs
load only the 5m prices, so their data fingerprint is `e4c4f319e765`. Their 5m prices are the same as the core's,
checked, and the crossover rows of all five timing runs match to the cent. Configs: delay 1h `dc4d86d79d25`,
3h `c3460292447c`, 6h `22b554439b13`, 12h `c7742297fdb6`, core `7d7507580b54`. Each delay's net matches
`quantlab-rnd run`. The loader flagged nine missing weekdays (possible closures) and seven intraday gaps.
Holdouts were not run.

Raw results: timing for [delay 1h](raw/core_delay_1h_timing.json), [3h](raw/core_delay_3h_timing.json),
[6h](raw/core_delay_6h_timing.json), [12h](raw/core_delay_12h_timing.json) and, from Phase B,
[the core](raw/core_timing.json).

```
quantlab-rnd run --config src/quantlab/configs/studies/core_delay_1h.yaml --format text
quantlab-rnd run --config src/quantlab/configs/studies/core_delay_3h.yaml --format text
quantlab-rnd run --config src/quantlab/configs/studies/core_delay_6h.yaml --format text
quantlab-rnd run --config src/quantlab/configs/studies/core_delay_12h.yaml --format text
quantlab-rnd timing --config src/quantlab/configs/studies/core_delay_1h.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_delay_3h.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_delay_6h.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/studies/core_delay_12h.yaml --shifts 10000 --seed 42 --format json
```

Save each timing output as `reports/research/raw/core_delay_<length>_timing.json`. Thinning, costs saved and the
blend's net, costs and trades are arithmetic on the same fields, with the same weights as S\*. For the blend, the
net, costs and trades are estimates.

<details>
<summary>The selection table from the saved timing results</summary>

```python
import json
from pathlib import Path

import numpy as np

raw = Path("reports/research/raw")
names = ["core", "core_delay_1h", "core_delay_3h", "core_delay_6h", "core_delay_12h"]
runs = {n: json.loads((raw / f"{n}_timing.json").read_text()) for n in names}
for period in ["2020-2022", "2023-2025"]:
    for label, w in runs["core"]["periods"][period]["windows"].items():
        c = w["MA crossover"]
        q, s = {}, {}
        for n in names:
            v = runs[n]["periods"][period]["windows"][label]
            assert v["MA crossover"] == c  # the same crossover in every run
            q[n] = v["strategy"]["avg_units"] / c["avg_units"]
            s[n] = v["strategy"]["timing_pnl"] - q[n] * c["timing_pnl"]
        # The delays, longest first, with the crossover as a delay of 0 (q = 1, S = 0).
        qs = [q[n] for n in names[:0:-1]] + [1.0]
        ss = [s[n] for n in names[:0:-1]] + [0.0]
        assert np.all(np.diff(qs) >= 0) and q["core"] >= qs[0]
        s_star = np.interp(q["core"], qs, ss)
        print(period, label, f"q {q['core']:.3f}", f"S core {s['core']:+.1f}", f"S* {s_star:+.1f}",
              f"A {s['core'] - s_star:+.1f}", " ".join(f"{n[11:]} {q[n]:.3f} {s[n]:+.1f}" for n in names[1:]))
```

</details>

<details>
<summary>The check that each delay holds the crossover's bars aged D or more</summary>

Uses private helpers in `rnd.py`, as on `7a89c7b`. Age is observed five-minute bars since the crossover's
executed entry, counted through the warm-up as the gate counts it, so there are no exceptions.

```python
import numpy as np
import pandas as pd
from quantlab import rnd
from quantlab.baselines import run_baseline
from quantlab.strategies.trend_following import TrendStrategy

D = {"1h": 12, "3h": 36, "6h": 72, "12h": 144}
core = rnd._load_config("src/quantlab/configs/studies/core.yaml")
prepared = rnd.prepare_periods(core, rnd._tuning_periods(core, with_holdout=[]))
base = run_baseline("ma_crossover", core, prepared=prepared)
for p in prepared:
    b = base[p.name]
    held = b.contract_units.to_numpy()
    ix = np.flatnonzero(held[:-1])
    # Bars the crossover has been long at each close, counted through the warm-up.
    on = TrendStrategy(**core["trend"]).generate_positions(p.prices).reindex(p.prices.index).fillna(0).to_numpy() > 0
    run = pd.Series(on).groupby((~on).cumsum()).cumsum().to_numpy()
    at = p.prices.index.get_indexer(b.index)
    assert at[0] > 0 and (at >= 0).all()
    age = run[at - 1][ix] - 1  # interval i is held on the decision at bar i - 1
    assert (age >= 0).all()
    first = np.flatnonzero(np.diff(ix) > 1)[0] + 1  # intervals in the first crossover long
    print(p.name, "first long: age at start", age[0], "measured intervals", first)
    prev = held
    for k, d in D.items():
        cfg = rnd._load_config(f"src/quantlab/configs/studies/core_delay_{k}.yaml")
        x = rnd.run_config_periods(cfg, prepared=prepared)[p.name].contract_units.to_numpy()
        assert (x <= prev).all()  # a subset of the crossover and of every shorter delay
        prev = x
        kept = x[:-1][ix] == 1
        assert (kept == (age >= d)).all()
        print(p.name, k, "held", kept.sum(), "of", len(ix), "| first long", kept[:first].sum())
```

</details>
