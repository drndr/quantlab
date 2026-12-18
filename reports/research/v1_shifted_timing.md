# Is v1's timing better than that of its own positions, shifted?

17 December 2026 · XAUUSD · [v1](../../src/quantlab/configs/research/trend_based_gates_v1.yaml) ·
follows [exposure and timing](v1_exposure_timing.md)

**In 2023–25 v1's timing beat 99.4% of randomly shifted versions of its own positions. In 2020–22 it beat 83.7%, so
about one shift in six did as well or better. v1 was chosen on these same years, so neither figure is a p-value.
The timing looks exceptional in one market, and has not been shown to transfer.**

## Method

Slide the executed positions along the price history and see what they would have earned. Positions that leave at the end
of a block re-enter at its start. Every shift keeps the block's trades, sizes and flat time, and only breaks their
link to the prices. Average exposure stays the same, so ranking by timing is the same as ranking by gross P&L.

- **Annual (primary):** an independent shift in each calendar year.
- **Global:** one shift over the three-year period. It also credits holding more in stronger years.
- **Quarterly:** an independent shift in each quarter. It gives no credit for holding more in stronger quarters.

Global percentiles use every offset of the period, so they are exact. Annual and quarterly ones use 10,000 random
combinations of each block's offsets (seed 42). All runs get the same shifts. **Gate increment** is gated 1 oz minus the
ungated MA crossover, compared shift by shift. The **percentile** is the share of shifts below the actual timing. The
**exceedance** is the share that did as well or better. Costs are left out.

## Primary result: annual shifts

USD. Actual timing is measured from each year's own average position.

| | | Actual | Median | P5 | P95 | P99 | Percentile | Exceedance |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **2020–22** | **v1** | 414 | −20 | −712 | 709 | 1,198 | 83.7 | 0.1634 |
|   | Gated 1 oz | 218 | −10 | −366 | 368 | 623 | 84.7 | 0.1528 |
|   | MA crossover | −60 | −9 | −422 | 406 | 647 | 41.9 | 0.5807 |
|   | Gate increment | 278 | 3 | −381 | 380 | 536 | 88.7 | 0.1130 |
| **2023–25** | **v1** | 2,527 | −35 | −1,104 | 1,166 | 1,959 | 99.4 | 0.0065 |
|   | Gated 1 oz | 1,248 | −18 | −564 | 591 | 978 | 99.4 | 0.0065 |
|   | MA crossover | 613 | −9 | −643 | 635 | 1,022 | 94.5 | 0.0548 |
|   | Gate increment | 635 | 0 | −576 | 598 | 894 | 96.0 | 0.0404 |

Percentiles by year:

| | v1 | Gated 1 oz | MA crossover | Gate increment |
|---|---:|---:|---:|---:|
| 2020 | 75 | 73 | 45 | 78 |
| 2021 | 70 | 75 | 30 | 88 |
| 2022 | 72 | 71 | 62 | 58 |
| 2023 | 98 | 98 | 26 | 100 |
| 2024 | 92 | 90 | 71 | 78 |
| 2025 | 99 | 99 | 97 | 76 |

## Global and quarterly shifts

| | | Actual | Median | P5 | P95 | P99 | Percentile | Exceedance |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Global (exact), 2020–22** | **v1** | 433 | −4 | −702 | 679 | 992 | 85.33 | 0.1467 |
|   | Gated 1 oz | 226 | −2 | −363 | 352 | 519 | 85.72 | 0.1428 |
|   | MA crossover | −46 | −5 | −422 | 418 | 607 | 43.57 | 0.5643 |
|   | Gate increment | 272 | 0 | −375 | 382 | 551 | 88.16 | 0.1184 |
| **Global (exact), 2023–25** | **v1** | 2,668 | −15 | −1,153 | 1,141 | 1,700 | 99.76 | 0.0024 |
|   | Gated 1 oz | 1,318 | −8 | −584 | 579 | 864 | 99.76 | 0.0024 |
|   | MA crossover | 658 | −11 | −634 | 642 | 921 | 95.42 | 0.0458 |
|   | Gate increment | 660 | −4 | −579 | 589 | 862 | 96.61 | 0.0339 |
| **Quarterly, 2020–22** | **v1** | 331 | −20 | −732 | 778 | 1,203 | 77.8 | 0.2220 |
|   | Gated 1 oz | 176 | −11 | −373 | 398 | 621 | 78.3 | 0.2167 |
|   | MA crossover | −98 | −22 | −439 | 510 | 884 | 38.4 | 0.6155 |
|   | Gate increment | 274 | 0 | −412 | 403 | 565 | 86.7 | 0.1331 |
| **Quarterly, 2023–25** | **v1** | 2,360 | −49 | −1,230 | 1,318 | 2,303 | 99.1 | 0.0094 |
|   | Gated 1 oz | 1,163 | −24 | −624 | 669 | 1,165 | 99.0 | 0.0101 |
|   | MA crossover | 565 | −34 | −682 | 759 | 1,604 | 90.8 | 0.0923 |
|   | Gate increment | 598 | 4 | −614 | 616 | 859 | 94.4 | 0.0556 |

## What this shows

- **2020–22 is not exceptional.** v1's $414 is well inside the range of its shifts (P95: $709). The three
  scopes put it between the 78th and 85th percentile; the exact global figure is 85.33.
- **2023–25 is.** v1's $2,527 is above its shifts' P99 of $1,959. The exact global percentile is 99.76,
  the quarterly one 99.1.
- **The ungated signal also ranks higher later.** With the same rule it goes from the 42nd percentile to the 95th, mostly
  because of 2025. That suggests a market that suited trend rules explains part of the change, but this test can't say how much.
- **The gates' contribution is positive but less clear.** It ranks at the 89th percentile in 2020–22 and the 96th in 2023–25.
  It beats the median shift in every year, but only 2023 (99.5) stands out. 2022 is at 58.5.
- **Sizing barely matters here.** v1 and gated 1 oz rank within 1.1 percentile points of each other in every scope.
- **Most of the timing sits inside quarters.** With quarterly averages v1 keeps $331 of its $433 in 2020–22 and $2,360 of its
  $2,668 in 2023–25. The rest comes from holding more in stronger quarters and years.

The research proposal had set the bar at beating 95% of shifts in both periods. v1 clears it only in 2023–25.

## What distorts the percentiles

| Issue | Effect on v1's percentile |
|---|---|
| Selection on the same years | Too high, by an unknown amount |
| Shifts that look ahead | Too low |
| Calendar disruption | Either way; not measured |
| Circular boundaries | Expected to be small; not measured |
| Neighbouring offsets | None: each replicate draws its offsets independently |

- **Selection bias.** This is the main problem, and shifting can't remove it. February logged about 700 candidate runs,
  some repeated, and v1's rules are what it picked. Each shifted path gets one try. The crossover's 30/110 averages were chosen the
  same way. The June block was picked because June lost money in these years, so the gate increment includes that choice.
- **Shifts that look ahead.** A trend signal turns on after a rise. Moved a few hours earlier, the same positions catch the
  rise itself: six hours earlier, v1's timing would be $8,605 in 2020–22 and $15,316 in 2023–25. Such shifts stretch
  the upper tail, most of all in short blocks. Without shifts to up to a week earlier, v1's annual percentiles are
  86.0 and 100.0, and its quarterly ones 87.2 and 100.0. The conclusions hold.
- **Calendar disruption.** Shifted positions trade through June and FOMC statements, are flat at other times instead, and
  cross weekends and sessions they would not have. As a sensitivity check, shifts in fixed steps of 276 bars (23 hours
  of 5-minute bars) give annual percentiles of 84.8 and 100.0. Session irregularities mean such steps
  do not keep trading times, so this says nothing about time of day. Nothing here separates out the June and FOMC windows.
- **Circular boundaries.** Each block's last position is joined to its first, which can cut or merge a trade. That is at most
  one join per block, against about 150 trades a year or 40 a quarter. No costs are charged for it.
- **Neighbouring offsets.** Offsets a few bars apart give almost the same path. That does not bias the Monte Carlo estimates,
  because each replicate draws its offsets independently. Their standard error at 10,000 replicates is about
  0.4 percentile points for 2020–22 and 0.1 for 2023–25. Global percentiles need no sampling.
- **Many comparisons.** There are three scopes, four rows and six years. Some high percentile is to be expected, so the annual
  period totals were named as primary in advance.

## What it does not show

A high percentile says the positions fitted these prices unusually well. It does not say the fit came from skill rather than
from choosing the rules on these prices, or that it will last. 2023–25 was also one strong rise in gold, so it is
closer to one favourable case than to three. The cleaner tests are data that played no part in the choice, and v1
on mirrored prices, which is still deferred.

## Reproduction

Code: `9ce83b7` plus `--shifts`, committed with this report. Prices `70519237b93a`, calendar and rates `ab886828771b`.
Holdouts were not run. A position set at one close earns the next price change, as in the engine. Rolled position paths
booked by the engine itself gave the same timing to the cent.

```
quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v1.yaml --shifts 10000 --seed 42 --format text
```

<details>
<summary>Reproduce the look-ahead and fixed 276-bar checks (Python, from the repo root)</summary>

```python
from dataclasses import replace
from types import SimpleNamespace
import numpy as np
from quantlab import rnd
from quantlab.engine.metrics import circular_timing
from quantlab.pipeline import backtest_config, prepare_periods, run_config_periods
from quantlab.strategies import TrendStrategy

cfg = rnd._load_config("src/quantlab/configs/research/trend_based_gates_v1.yaml")
prepared = prepare_periods(cfg, rnd._tuning_periods(cfg, with_holdout=[]))
one_oz = replace(backtest_config(cfg), max_size=1.0)
runs = {
    "strategy": run_config_periods(cfg, prepared=prepared),
    "gated 1 oz": run_config_periods(cfg, prepared=prepared, bt_config=one_oz),
    "MA crossover": run_config_periods(cfg, prepared=prepared, strategy=TrendStrategy(**cfg["trend"])),
}
rng, week = np.random.default_rng(42), 1380  # 5-minute bars
offsets = {
    "no shift to up to a week earlier": lambda n, size: rng.integers(n - week, size=size),
    "fixed 276-bar steps": lambda n, size: 276 * rng.integers(n // 276, size=size),
}
for p in prepared:
    frames = {run: f[p.name] for run, f in runs.items()}
    for label, draw in offsets.items():
        study = rnd.shift_period(frames, p.prices, 10_000, SimpleNamespace(integers=draw))
        for scope in ("annual", "quarterly"):
            print(p.name, label, scope, {run: round(r["percentile"], 1) for run, r in study[scope]["total"].items()})
    oz = frames["strategy"]["contract_units"].to_numpy()[:-1]
    cycle = circular_timing(oz, np.diff(p.prices.loc[frames["strategy"].index].to_numpy()))
    print(p.name, "timing if positions were 6 hours earlier:", cycle[-72].round())
```

</details>
