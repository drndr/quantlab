# Can existing gates, recombined or retuned, beat v1?

19 December 2026 · XAUUSD · tuning periods only · search over existing gates and parameters ·
[C1's config](../../src/quantlab/configs/research/trend_based_gates_v3.yaml), stamped as v3 for the explorer, not adopted

**No setting passes every rule, so `current.yaml` stays v1. The best that adds no gate, C1, changes four of v1's
settings. It makes +87.97% (−10.90%), Sharpe 1.18, in 2020–22 and +381.93% (−15.32%), Sharpe 2.17, in 2023–25:
469.90% against v1's 393.36%, ahead of v1 in all six years, on a plateau of neighbouring settings and through
+$0.20/oz of slippage. But the two periods disagree about almost every change: across 2,160 combinations their
Sharpe rankings correlate at −0.53. C1 is not in the top 10% of either period alone, which one guard required.
On mirrored gold, the one path it was not tuned on, C1 does worse than v1 in both periods, and so do three of
its four changes (the sizing one is about neutral). Its gain looks fitted to gold's actual path in 2020–25, and
the holdouts, run afterwards at the user's request, confirm it: C1 does worse than v1 in 2019 (−6.57% against
−5.58%) and in 2026 (+127.63% (−26.57%) against +149.68% (−18.27%)). C1 is rejected.**

## Rules fixed before the search

Written on 19 December 2026 before any search run. Tuning periods only: 2020–22 and 2023–25. No holdouts.
No change to Python source, the CLI or the stamps. The search code is temporary and kept outside the repo; the
report gives it in full.

**Starting point.** v1 (the frozen stamp `trend_based_gates_v1.yaml`, which `current.yaml` equals): +38.58% (−17.13%), Sharpe 0.60 in 2020–22; +354.78% (−14.97%),
Sharpe 2.13 in 2023–25; 393.36% in total. Every year is profitable, but 2021 and 2022 made $19 and $56, and 2025
made $2,501 of the $3,934. v1's gates and settings were chosen in February on these same years, so v1 is
already the winner of an earlier in-sample search.

**Question.** Do the existing gates, with other settings or in other combinations, give a strategy that is
better in both tuning periods and does not depend on one narrow setting?

**Search space.** The base EMA or SMA crossover on 5m closes and every registered gate except `corr` (its
XAGUSD and EURUSD data are not downloaded): `ema_sep`, `nochop`, `htf_confirm`, `time_filter` (FOMC window
only), `ema_strength_sizing`, `churn`, `shock_exit`, `mid_loss_limiter`, `no_recovery_exit`,
`profit_milestone`, `rolling_max_exit`. Sizes stay whole ounces, 1 or 2, as the account allows. No new month
blocks are searched: picking calendar months on six years is mostly noise. Removing June's block is allowed.

**What counts as better than v1.** At configured costs, a candidate must have:

1. a higher Sharpe than v1 in both periods (0.5970 and 2.1279, compared unrounded);
2. a maximum drawdown within 20% in both periods;
3. a total return of at least v1's 393.361%;
4. a positive return in both periods at +$0.10/oz slippage per side.

**Guards against overfitting.** Thousands of settings will be tried, and the best of them looks better than it
is. So a finalist must also:

- **sit on a plateau:** in its one-step neighbourhood (each tuned parameter moved one step either way, alone),
  the median neighbour still meets conditions 1 and 2;
- **be visible from either period alone:** within its search stage, rank in the top 10% by Sharpe on 2020–22
  alone and on 2023–25 alone;
- **survive costs:** stay positive in both periods at +$0.20/oz per side;
- **hold up by year:** lose in no more years than v1 (none).

The report gives the number of settings tried. A finalist that meets everything is a candidate for
`current.yaml`, not a new stamp, and its holdouts stay closed unless the user asks.

**Falsification.** If no setting meets the four conditions and the guards, the existing gates have nothing
robust left to give on these years, and further work should look for new information (other data, other
signals) rather than retune these.

**Decision this can change.** Whether `current.yaml` moves away from v1.

## The search

2,832 settings attempted in four stages, each built on the one before, and 2,831 ran: Stage A's `trend.fast=120`
fails validation, since the fast EMA must be shorter than the slow one (110). Then checks: 81 neighbourhood and
slippage runs (C1, v1, and C1 with an 8σ shock exit), 16 for the factorial and 499 on mirrored gold. Every setting
ran at configured costs. Stage A also ran at +$0.10/oz per side; the other stages compute that from turnover, since net
is linear in slippage for fixed positions (checked on v1: +20.84% both ways).

| Stage | Settings | What changed | What came out |
|---|---:|---|---|
| A | 190 (189 ran) | One setting of v1 at a time; each gate off; each unused gate added | Only a 15m `htf_confirm` (SMA 20/100, 24/96 or 30/75) lifts both periods a little. `nochop` EMA 50 doubles 2020–22 (+82.7%, Sharpe 1.09) but costs 2023–25 (Sharpe 1.95). Removing any gate or the June block hurts. |
| B1 | 450 | `nochop` EMA × lookback × share of closes, with and without `htf_confirm` 20/100 | v1's `nochop` is near the top of the grid for 2023–25 (2.13) and near the bottom for 2020–22 (0.60). A plateau at EMA 40–50, 24–26 of 40 closes gives 2020–22 Sharpe 1.0–1.17 and 2023–25 1.95–2.10. |
| B2 | 32 | Slow regime filters: 15m SMAs of 1 to 20 days, 60 days of warm-up | Waiting for a multi-day uptrend cuts the start of the 2023–25 rallies (Sharpe 1.7–1.9). v1 at 60 days of warm-up is identical to v1. |
| C | 2,160 | `nochop` (6) × `htf_confirm` (5) × shock exit (3) × sizing (3) × stagnation exit (4) × `sep_k` (2) | 482 meet the four conditions, 378 with no losing year. None is in the top 10% of both periods. |

Stage C's grid:

| Setting | Values |
|---|---|
| `nochop` EMA / lookback / closes | 20/40/25 (v1), 30/40/25, 40/40/24, 40/40/25, 40/40/26, 50/40/26 |
| `htf_confirm` 15m SMA | none, 20/100, 24/96, 30/75, 50/200 |
| `shock_exit` | 0.7% (v1), 1.0%, 8σ over 96 bars |
| `ema_strength_sizing` | v1, EMA fast 30, `strong_k` 0.05 |
| Extra exit | none, `no_recovery_exit` 48 bars / −0.5%, `rolling_max_exit` 48 of 96 bars / +0.2%, `profit_milestone` 96 bars / +0.3% |
| `ema_sep` `sep_k` | 0.07 (v1), 0.2 |

**The periods disagree.** The rank correlation of Sharpe between 2020–22 and 2023–25, across the settings of each
stage, is +0.26 in A, −0.26 in B1 and −0.53 in C. Stage A's is positive mostly because most single changes make
both periods worse. Once the search moves among good settings, what helps one period costs the other.

## The finalist: C1

Picked after seeing Stage C's results, not by a rule fixed beforehand. Of the 378 settings that meet all four
conditions and have no losing year, ranked by the sum of the two periods' Sharpe ratios, C1 is the best that adds
no gate (1.181 + 2.166 = 3.347), and 8th overall. The seven above it all add `rolling_max_exit` or
`no_recovery_exit`. The best, C1 with `rolling_max_exit`, scores slightly higher: 1.200 + 2.182 = 3.381,
+88.70% (−11.17%) and +381.05% (−15.38%). C1 was preferred because it needs no extra gate. C1 is v1 with:

| Setting | v1 | C1 |
|---|---|---|
| `nochop` `ema` (15m) | 20 | 40 |
| `ema_sep` `sep_k` | 0.07 | 0.2 |
| `shock_exit` `shock_exit_abs_ret` | 0.007 | 0.01 |
| `ema_strength_sizing` `ema_fast` (15m) | 40 | 30 |

| Configured costs | 2020–22 | 2023–25 | Total | Trades | Time long |
|---|---|---|---:|---|---|
| v1 | +38.58% (−17.13%), Sharpe 0.60 | +354.78% (−14.97%), Sharpe 2.13 | 393.36% | 461 / 477 | 22% / 26% |
| C1 | +87.97% (−10.90%), Sharpe 1.18 | +381.93% (−15.32%), Sharpe 2.17 | 469.90% | 458 / 484 | 25% / 28% |

Return (maximum drawdown). Trades and time long are 2020–22 / 2023–25. The bootstrap interval of C1's 2020–22
Sharpe, from `quantlab-rnd run`, is 0.19 to 2.02; it contains v1's 0.60.

| Net by year, USD | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| v1 | 311 | 19 | 56 | 441 | 607 | 2,501 |
| C1 | 648 | 81 | 151 | 508 | 757 | 2,554 |

| Slippage per side | 2020–22: configured | +$0.10 | +$0.20 | 2023–25: configured | +$0.10 | +$0.20 |
|---|---:|---:|---:|---:|---:|---:|
| v1 | +38.58% | +20.84% | +3.10% | +354.78% | +336.12% | +317.46% |
| C1 | +87.97% | +69.69% | +51.41% | +381.93% | +362.61% | +343.29% |

## Conditions and guards

The thresholds are v1's unrounded figures from the [frozen stamp](../../src/quantlab/configs/research/trend_based_gates_v1.yaml):
Sharpe 0.59705 and 2.12794, total 393.36097%. Rounding them changes none of the counts below.

| | C1 |
|---|---|
| 1. Higher Sharpe than v1 in both periods | yes: 1.18 and 2.17 |
| 2. Drawdown within 20% in both | yes: −10.90% and −15.32% |
| 3. Total of at least 393.36% | yes: 469.90% |
| 4. Positive in both at +$0.10/oz | yes: +69.69% and +362.61% |
| Plateau: median neighbour meets 1 and 2 | yes, narrowly: Sharpe 1.161 and 2.135 (against 0.597 and 2.128) |
| Top 10% by Sharpe on each period alone, within Stage C | **no**: 81st and 87th percentiles (thresholds 1.22 and 2.18) |
| Positive at +$0.20/oz | yes: +51.41% and +343.29% |
| No losing year | yes, and ahead of v1 in all six |

No Stage C setting passes the per-period guard: the best joint ranks are the 85th and 90th percentiles. The guard
was written to catch exactly this, a search whose periods disagree, so it stands as a fail.

**Neighbourhood.** 13 settings, each moved one step either way alone (steps from the search grids: `nochop` EMA
±10, closes ±1, lookback ±10 at the same share; `sep_k` ±0.05; `ema_sep` EMAs ±10 and ±50, ATR ±6; sizing EMAs
±10 and ±50, `strong_k` ±0.05; shock ±0.2 points; crossover ±5 and ±10). 13 of C1's 26 neighbours meet conditions
1 and 2. Its weak side is `nochop`: lookback 30 drops 2020–22 to +40.0% (Sharpe 0.61), lookback 50 drops 2023–25
to Sharpe 1.95, and EMA 30 or 50 cost 2023–25 too. v1's own neighbourhood is narrower: median Sharpe 0.55 and 2.11,
and `nochop` EMA 10 drops 2020–22 to +8.1% (Sharpe 0.21).

## Which change does what

Every on/off combination of the four changes (1 = C1's value):

| `nochop` 40 | `sep_k` 0.2 | Shock 1% | Sizing 30 | 2020–22 | 2023–25 | Total | Mirrored 2020–22 | Mirrored 2023–25 |
|:-:|:-:|:-:|:-:|---|---|---:|---|---|
| 0 | 0 | 0 | 0 | +38.6%, 0.60 | +354.8%, 2.13 | 393.4% | +33.0%, 0.55 | −35.7%, −0.64 |
| 0 | 0 | 0 | 1 | +42.9%, 0.64 | +354.9%, 2.11 | 397.7% | +34.2%, 0.54 | −35.3%, −0.61 |
| 0 | 0 | 1 | 0 | +44.2%, 0.67 | +357.6%, 2.10 | 401.8% | +24.0%, 0.39 | −37.9%, −0.67 |
| 0 | 1 | 0 | 0 | +34.2%, 0.54 | +362.8%, 2.17 | 397.0% | +29.2%, 0.48 | −37.3%, −0.70 |
| 1 | 0 | 0 | 0 | +87.6%, 1.17 | +358.1%, 2.10 | 445.7% | +26.0%, 0.43 | −41.0%, −0.69 |
| 1 | 1 | 0 | 0 | +76.5%, 1.05 | +379.1%, 2.19 | 455.7% | +23.8%, 0.39 | −42.6%, −0.75 |
| 1 | 1 | 1 | 0 | +84.3%, 1.15 | +381.9%, 2.17 | 466.2% | +20.1%, 0.33 | −45.8%, −0.82 |
| 1 | 1 | 1 | 1 | +88.0%, 1.18 | +381.9%, 2.17 | 469.9% | +19.5%, 0.33 | −46.0%, −0.82 |

Return, Sharpe. The other eight combinations are in the raw file. `nochop` EMA 40 makes most of the 2020–22 gain;
`sep_k` 0.2 wins back 2023–25; the shock exit and the sizing change add a few points in 2020–22. On mirrored gold
every change except sizing makes both periods worse, alone and together.

## Where the gain comes from

From `quantlab-rnd timing` at configured costs, USD:

| | Period | Net | Exposure | Timing | Commission and spread | Swap | Average oz |
|---|---|---:|---:|---:|---:|---:|---:|
| v1 | 2020–22 | 386 | 130 | 433 | 133 | 44 | 0.43 |
| C1 | 2020–22 | 880 | 150 | 919 | 137 | 51 | 0.49 |
| v1 | 2023–25 | 3,548 | 1,287 | 2,668 | 140 | 267 | 0.52 |
| C1 | 2023–25 | 3,819 | 1,413 | 2,843 | 145 | 291 | 0.57 |

C1's gain is timing: +$486 in 2020–22 and +$175 in 2023–25, against +$20 and +$125 of exposure and a few dollars
more of costs. Against annual circular shifts (10,000, seed 42), C1's timing ranks at the 97.0th and 99.4th
percentiles (v1: 83.7th and 99.4th), and its gates' increment over the crossover at the 98.3rd and 97.8th (v1:
88.7th and 96.0th). These ranks are descriptive only: C1 was picked on these same years, so they are biased upward.

## On mirrored gold

`quantlab-rnd timing --mirror` turns each period's prices into P0²/P, so falls become rises of the same size (the
[mirrored study](v1_mirrored_timing.md) describes it). None of the search used it.

| Mirrored gold | 2020–22 | 2023–25 |
|---|---|---|
| v1 | +32.97% (−23.58%), Sharpe 0.55 | −35.74% (−40.56%), Sharpe −0.64 |
| C1 | +19.53% (−33.55%), Sharpe 0.33 | −45.97% (−51.03%), Sharpe −0.82 |

Of Stage C's 482 settings that meet the four conditions on gold, 11 also beat v1's mirrored Sharpe in both periods,
and across the 482 the gold and mirrored rankings correlate at −0.35: the better a setting does on gold, the worse it
tends to do on the mirror. All 11 keep v1's `nochop`, `sep_k` and shock exit; they add a 15m `htf_confirm` (20/100
or 24/96) or a `no_recovery_exit`, and gain 6 to 18 points of total return on gold. Picking one of them would now use the
mirror for selection, so they are noted, not proposed.

Part of C1's mirrored loss in 2023–25 is only that it is long more often (0.32 oz on average against 0.28) in what
is, mirrored, a long fall. That doesn't explain 2020–22, where both are profitable and C1 still makes less.

## What this means

- **v1 sits on a narrow ridge.** Its `nochop` setting is close to the best for 2023–25 and close to the worst
  for 2020–22, and its one-step neighbours lose much of 2020–22. February's choice favoured the later years.
- **The existing gates trade one period for the other.** Almost every change that helps 2020–22 costs 2023–25,
  and the reverse. C1 is the best compromise found without an extra gate, and its gain is real on these years: in every year, on a
  plateau, at higher costs.
- **It doesn't carry over to a different path.** On mirrored gold C1 does worse than v1 in both periods, and the
  settings that look best on gold tend to do worse there. That pattern, more than any single number, suggests the
  search is fitting gold's path in 2020–25.
- **Decision.** By the rules fixed beforehand, no finalist qualifies, and `current.yaml` stays v1. C1 is kept as a
  study config. Its holdouts, 2019 and 2026, were the first evidence it was not chosen on; they were run
  afterwards, at the user's request, and are below. The v2 finalist had passed its tuning-period checks and then
  did worse than v1 on both holdouts.
- **Further tuning of these gates on these years is unlikely to help.** A real step needs information the search
  could not use: the `corr` gate's silver and euro data (not downloaded), other markets, or a short side.

## The holdouts

Run on 19 December 2026 at the user's request, after everything above was written, with prices through
18 December 2026. v1 was rerun on the same data and matches the journal's holdout table exactly.

| Holdout | v1 | C1 |
|---|---|---|
| 2019 | −5.58% (−22.06%), Sharpe −0.28 | −6.57% (−21.61%), Sharpe −0.29 |
| 2026 | +149.68% (−18.27%), Sharpe 1.68 | +127.63% (−26.57%), Sharpe 1.46 |

| Net by month, USD | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2019, v1 | 40 | 0 | 24 | 3 | −12 | 0 | −8 | 21 | −66 | −56 | −34 | 33 |
| 2019, C1 | 26 | 16 | 20 | 1 | −30 | 0 | −27 | 41 | −49 | −56 | −36 | 27 |
| 2026, v1 | 1,397 | −45 | 42 | −59 | −80 | 0 | 99 | 474 | −68 | −102 | 100 | −261 |
| 2026, C1 | 1,421 | 33 | 114 | −195 | −19 | 0 | 13 | 515 | −108 | −267 | 130 | −360 |

2026 runs to 18 December. June is blocked in both.

- **C1 is worse on both holdouts,** as the mirrored-gold check suggested and the v2 finalist was before it. In 2026
  it breaks the 20% drawdown cap: −26.57% from 24 August to the end of the data, still open, against v1's −18.27%.
- **It isn't one bad month.** C1 is ahead in six of 2026's eleven traded months and behind in five, but its losing
  months (April, September, October, December) cost more than its winning ones gain. In 2019 the two are within
  $10 of each other.
- **Decision: C1 is rejected.** `current.yaml` stays v1. The tuning-period gain did not survive outside the years
  it was chosen on, which supports the conclusion above: these gates have little robust left to give on 2020–25,
  and the next step should bring in new information rather than retune them.
- Both holdouts have now been used to judge C1. They should not be used to choose between other settings from
  this search.

## Limitations

- **In-sample.** 2,831 settings ran on the years they are judged on; the best of them is biased upward.
  The search was adaptive: Stage C's grid came from Stages A and B.
- **Mirrored gold is not a market.** Gold falls differently from how it rises, so a setting can fail on the mirror
  for reasons that wouldn't matter in real trading. It is a check of generality, not a holdout.
- **Wide uncertainty.** The bootstrap interval of C1's 2020–22 Sharpe (0.19 to 2.02) contains v1's.
- **Neighbourhood steps** are the search grids' spacing, one parameter at a time; interactions are tested only
  through the factorial of the four changes.
- **Costs** are the configured model plus a flat slippage per side.

## Reproduction

The search ran on `4a98f33`; the CLI checks on `8691421` (it changed only the explorer's reports, not the strategy,
engine or pipeline, last changed in `414247d`). Calendar and rates `ab886828771b`, data `70519237b93a`. C1's
config hash `8bfccf086e07`, v1's `fa59ab3aa307`. The search and its checks used the tuning periods only; the
holdouts were run once afterwards, for C1 and v1, with the commands below.

**Warnings.** The loader's data warnings are the same for every setting on a given load: 6 missing weekdays and 1
intraday gap (18 October 2022 15:30) in 2020–22; 3 missing weekdays and 6 intraday gaps in 2023–25; the 60-day
warm-up of Stage B2 adds none. The search harness suppressed warnings, so it kept no margin warnings for its runs.
None could have fired: equity never falls below $1,000 × (1 − maximum drawdown), and 2 oz at the period's highest
close needs at most $207 (2020–22) or $455 (2023–25) of margin at 1:20. Over all 2,928 gold runs and 499 mirrored
runs the worst drawdowns keep the margin level at 160% or more, against the 100% warning level. None of the CLI runs
below warned about margin. The harness given here no longer suppresses warnings: data warnings print, and any
raised during a backtest are kept with its result.

```
quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v3.yaml --format json
quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v3.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v3.yaml --mirror --format json
quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v1.yaml --shifts 10000 --seed 42 --format json
quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v1.yaml --mirror --format json
```

Raw results in [`raw/`](raw/): `search_v3_stage_{a,b1,b2,c,d}.csv` (one row per setting, period and cost),
`search_v3_stage_c_mirror.csv` and `search_v3_stage_d_mirror.csv`, `search_v3_{c1,c2,v1}_neighbourhood.csv` (c2 is
C1 with the 8σ shock exit), and the
five JSON outputs above as `search_v3_c1_run.json` and `search_v3_{c1,v1}_timing{,_mirror}.json`. The holdout runs are
`search_v3_{c1,v1}_holdout.json`:

```
quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v3.yaml --with-holdout 2019 2026 --format json
quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v1.yaml --with-holdout 2019 2026 --format json
```

Holdout data fingerprint `7dabb37bc860`, calendar and rates `c924ae522e3c`, data through 18 December 2026. The raw
JSON files give C1's earlier path, `configs/studies/search_v3_c1.yaml`; the stamp is the same config (hash `8bfccf086e07`).

The search used a temporary harness, not the CLI: it loads each period once per worker process and runs settings in
parallel through `run_config_periods`, starting from the frozen v1 stamp. It is given here in full.
Replace `<repo>` with the repository's path and `<scripts>` with the folder that holds these files; each
stage script takes its output file name, e.g. `python stage_c.py c.json`.

<details>
<summary>The harness and config edits</summary>

`h.py`

```python
"""Search harness (temp): prepare the tuning periods once per worker, then score many configs.

Tuning periods only (2020-22, 2023-25); holdouts are never loaded.
"""
from __future__ import annotations

import os
for _v in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import copy
import json
import os
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

sys.path.insert(0, "<repo>/src")
os.chdir("<repo>")

from quantlab import rnd  # noqa: E402
from quantlab.configs.schema import validate_config_dict  # noqa: E402
from quantlab.engine.metrics import max_drawdown_percent, sharpe  # noqa: E402
from quantlab.pipeline import backtest_config, data_spec, prepare_periods, run_config_periods  # noqa: E402

SCRATCH = "<scripts>"
BASE_PATH = "src/quantlab/configs/research/trend_based_gates_v1.yaml"  # the frozen v1 stamp
_BASE = None
_CACHE: dict = {}
_PERIODS = None


def base() -> dict:
    global _BASE, _PERIODS
    if _BASE is None:
        _BASE = rnd._load_config(BASE_PATH)
        _PERIODS = rnd._tuning_periods(_BASE, with_holdout=[])
    return copy.deepcopy(_BASE)


def _prepared(cfg: dict):
    base()
    spec = data_spec(cfg, _PERIODS)
    if spec not in _CACHE:
        _CACHE[spec] = prepare_periods(cfg, _PERIODS)
    return _CACHE[spec]


def stats(bt: pd.DataFrame, cap: float = 1000.0) -> dict:
    eq = bt["equity"].astype(float)
    pos = bt["contract_units"].to_numpy() if "contract_units" in bt else None
    out = {
        "ret": (float(eq.iloc[-1]) / cap - 1) * 100,
        "dd": float(max_drawdown_percent(eq)),
        "sh": float(sharpe(eq)),
    }
    if pos is not None:
        on = pos > 0
        out["trades"] = int(((on[1:]) & (~on[:-1])).sum() + int(on[0]))
        out["expo"] = float(on.mean() * 100)
        out["avg_oz"] = float(pos.mean())
        out["turn_oz"] = float(np.abs(np.diff(pos, prepend=0.0)).sum())
    # yearly net in USD
    yr = eq.groupby(eq.index.year).last()
    first = pd.Series([cap], index=[yr.index[0] - 1])
    out["years"] = {int(y): float(v) for y, v in pd.concat([first, yr]).diff().dropna().items()}
    return out


def evaluate(cfg: dict, spreads=(4.0,)) -> dict:
    validate_config_dict(cfg)
    prepared = _prepared(cfg)  # data-quality warnings print here, once per worker and data set
    res = {}
    with warnings.catch_warnings(record=True) as caught:  # kept with the result, e.g. a low margin level
        warnings.simplefilter("always")
        for s in spreads:
            c = copy.deepcopy(cfg)
            c["costs"]["spread_per_lot"] = s
            btc = replace(backtest_config(c), initial_capital=1000.0)
            runs = run_config_periods(c, prepared=prepared, bt_config=btc)
            res[s] = {name: stats(bt) for name, bt in runs.items()}
    if caught:
        res["warnings"] = sorted({f"{w.category.__name__}: {w.message}" for w in caught})
    return res


def _job(item):
    key, cfg, spreads = item
    t = time.time()
    try:
        r = evaluate(cfg, spreads)
        return key, r, None, time.time() - t
    except Exception as e:  # keep the search going
        return key, None, repr(e), time.time() - t


def run_many(items, workers=10, log_every=50, out_path=None):
    """items: list of (key, cfg, spreads). Returns {key: result}."""
    results = {}
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for i, (key, r, err, dt) in enumerate(ex.map(_job, items, chunksize=1), 1):
            results[key] = r if err is None else {"error": err}
            if i % log_every == 0 or i == len(items):
                print(f"{i}/{len(items)} done, {time.time() - t0:.0f}s", flush=True)
                if out_path:  # save as we go, so a stopped run keeps its results
                    with open(os.path.join(SCRATCH, out_path), "w") as f:
                        json.dump(results, f)
    warned = [k for k, r in results.items() if r and "warnings" in r]
    print(f"{len(warned)} configs raised warnings during their backtests", *warned[:10], sep="\n  ", flush=True)
    return results


def summary(r: dict, s=4.0) -> dict:
    a, b = r[s]["2020-2022"], r[s]["2023-2025"]
    return {"r1": a["ret"], "d1": a["dd"], "s1": a["sh"], "r2": b["ret"], "d2": b["dd"], "s2": b["sh"],
            "tot": a["ret"] + b["ret"], "wdd": min(a["dd"], b["dd"]), "minsh": min(a["sh"], b["sh"]),
            "t1": a.get("trades"), "t2": b.get("trades")}
```

`cfgs.py`

```python
"""Config edits for the search (temp)."""
import copy


def idx(cfg, gate):
    for i, g in enumerate(cfg["pipeline"]):
        if g["gate"] == gate:
            return i
    return None


def setp(cfg, gate, **kw):
    c = copy.deepcopy(cfg)
    c["pipeline"][idx(c, gate)]["params"].update(kw)
    return c


def drop(cfg, gate):
    c = copy.deepcopy(cfg)
    c["pipeline"].pop(idx(c, gate))
    return c


def insert_before(cfg, before, gate, params):
    c = copy.deepcopy(cfg)
    i = idx(c, before) if before else len(c["pipeline"])
    c["pipeline"].insert(i, {"gate": gate, "params": dict(params)})
    return c


def trend(cfg, **kw):
    c = copy.deepcopy(cfg)
    c["trend"].update(kw)
    return c


def fomc(cfg, pre, post):
    c = copy.deepcopy(cfg)
    if pre is None:
        c["time_filter"].pop("events", None)
    else:
        c["time_filter"]["events"] = {"FOMC": {"pre_hours": pre, "post_hours": post}}
    return c


def months(cfg, block):
    c = copy.deepcopy(cfg)
    c["time_filter"]["months"] = {"block": list(block)}
    return c
```

</details>

<details>
<summary>Stage A, B1, B2 and C settings</summary>

`stage_a.py`

```python
"""Stage A: one setting at a time from v1, plus each gate off and each unused gate added."""
import json
import sys

import h
from cfgs import drop, fomc, insert_before, months, setp, trend

B = h.base()
items = []


def add(key, cfg):
    items.append((key, cfg, (4.0, 14.0)))


add("v1", B)
for f in [10, 15, 20, 25, 35, 40, 50, 60, 80, 90, 120]:
    add(f"trend.fast={f}", trend(B, fast=f))
for s in [60, 80, 90, 130, 150, 200, 250, 330, 440, 660]:
    add(f"trend.slow={s}", trend(B, slow=s))
for f, s in [(60, 220), (90, 330), (120, 440), (180, 660), (15, 55), (20, 75)]:
    add(f"trend={f}/{s}", trend(B, fast=f, slow=s))
add("trend.sma", trend(B, ma_kind="sma"))

for v in [10, 20, 30, 40, 70, 100, 150]:
    add(f"ema_sep.ema_fast={v}", setp(B, "ema_sep", ema_fast=v))
for v in [150, 200, 250, 400, 500, 700, 1000]:
    add(f"ema_sep.ema_slow={v}", setp(B, "ema_sep", ema_slow=v))
for v in [5, 10, 14, 40, 80]:
    add(f"ema_sep.atr_n={v}", setp(B, "ema_sep", atr_n=v))
for v in [0.0, 0.02, 0.04, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1.0]:
    add(f"ema_sep.sep_k={v}", setp(B, "ema_sep", sep_k=v))

for v in [5, 10, 15, 30, 50, 100]:
    add(f"nochop.ema={v}", setp(B, "nochop", ema=v))
for lb, mc in [(20, 13), (30, 19), (60, 38), (80, 50), (120, 75), (40, 20), (40, 22), (40, 28), (40, 30), (40, 34)]:
    add(f"nochop.lookback={lb},min={mc}", setp(B, "nochop", lookback=lb, min_closes=mc))
add("nochop.entry_held", setp(B, "nochop", entry_held=True))

for v in [20, 30, 50, 70, 100]:
    add(f"size.ema_fast={v}", setp(B, "ema_strength_sizing", ema_fast=v))
for v in [150, 200, 400, 600]:
    add(f"size.ema_slow={v}", setp(B, "ema_strength_sizing", ema_slow=v))
for v in [0.0, 0.05, 0.1, 0.15, 0.3, 0.4, 0.6, 0.8, 1.0, 1.5, 2.0]:
    add(f"size.strong_k={v}", setp(B, "ema_strength_sizing", strong_k=v))
add("size.always1", setp(B, "ema_strength_sizing", size_strong=1.0))
add("size.always2", setp(B, "ema_strength_sizing", size_base=2.0))
add("size.only_strong", setp(B, "ema_strength_sizing", size_base=0.0))

for v in [0.003, 0.004, 0.005, 0.006, 0.008, 0.009, 0.01, 0.012, 0.015]:
    add(f"shock.abs={v}", setp(B, "shock_exit", shock_exit_abs_ret=v))
for k in [4.0, 6.0, 8.0, 10.0, 12.0]:
    add(f"shock.sigma={k}", setp(B, "shock_exit", shock_exit_abs_ret=0.0, shock_exit_sigma_k=k))
for cd in [6, 12, 24, 48, 96, 288]:
    add(f"shock.cooldown={cd}", setp(B, "shock_exit", shock_cooldown_bars=cd))

for pre, post in [(None, None), (0.0, 0.5), (1.0, 0.5), (3.0, 0.5), (4.0, 0.5), (6.0, 0.5), (2.0, 0.0),
                  (2.0, 1.0), (2.0, 2.0), (2.0, 4.0), (12.0, 2.0), (24.0, 4.0)]:
    add(f"fomc={pre}/{post}", fomc(B, pre, post))
add("months.none", months(B, []))

for g in ["ema_sep", "nochop", "time_filter", "ema_strength_sizing", "shock_exit"]:
    add(f"drop.{g}", drop(B, g))
add("drop.time_filter_all", months(fomc(drop(B, "time_filter"), None, None), []))

for f, s in [(10, 30), (20, 60), (30, 75), (50, 200), (20, 100), (40, 160)]:
    add(f"htf={f}/{s}", insert_before(B, "time_filter", "htf_confirm", {"fast": f, "slow": s}))
for mo, cd in [(2, 0), (4, 0), (7, 0), (13, 0), (25, 0), (49, 0), (1, 6), (1, 12), (1, 24), (1, 48), (1, 96),
               (1, 288), (7, 24), (13, 48)]:
    add(f"churn={mo}/{cd}", insert_before(B, "time_filter", "churn", {"min_on_bars": mo, "cooldown_bars": cd}))
for mn, mx, r in [(13, 48, -0.01), (13, 48, -0.005), (6, 24, -0.005), (24, 96, -0.01), (12, 144, -0.015),
                  (6, 288, -0.02), (1, 1000, -0.01), (1, 1000, -0.02), (1, 1000, -0.03)]:
    add(f"midloss={mn}-{mx}@{r}", insert_before(B, None, "mid_loss_limiter",
                                                 {"min_bars": mn, "max_bars": mx, "stop_ret": r}))
for n, r in [(12, 0.0), (24, 0.0), (48, 0.0), (96, 0.0), (24, -0.003), (48, -0.005), (96, -0.005), (144, 0.0),
             (288, 0.0)]:
    add(f"norecov={n}@{r}", insert_before(B, None, "no_recovery_exit", {"bar_n": n, "min_ret": r}))
for n, r in [(12, 0.001), (24, 0.002), (24, 0.001), (48, 0.003), (48, 0.002), (96, 0.005), (96, 0.003),
             (144, 0.005), (288, 0.01)]:
    add(f"milestone={n}@{r}", insert_before(B, None, "profit_milestone", {"bar_n": n, "milestone_ret": r}))
for w, mn, r in [(24, 24, 0.0), (48, 48, 0.0), (96, 96, 0.0), (48, 96, 0.002), (96, 144, 0.002), (144, 144, 0.0)]:
    add(f"rollmax={w}/{mn}@{r}", insert_before(B, None, "rolling_max_exit",
                                               {"window_bars": w, "min_bars": mn, "min_peak_ret": r}))

if __name__ == "__main__":
    print(len(items), "configs", flush=True)
    h.run_many(items, workers=11, log_every=40, out_path=sys.argv[1])
```

`stage_b1.py`

```python
"""Stage B1: the nochop grid (ema x lookback x share of closes), without and with a 15m htf_confirm."""
import sys

import h
from cfgs import insert_before, setp

B = h.base()
items = []
for htf in [None, (20, 100)]:
    base = B if htf is None else insert_before(B, "time_filter", "htf_confirm", {"fast": htf[0], "slow": htf[1]})
    for ema in [20, 25, 30, 40, 50, 60, 70, 80, 100]:
        for lb in [30, 40, 50, 60, 80]:
            for frac in [0.55, 0.6, 0.625, 0.65, 0.7]:
                mc = round(frac * lb)
                key = f"htf={htf}|nochop={ema}/{lb}/{mc}"
                items.append((key, setp(base, "nochop", ema=ema, lookback=lb, min_closes=mc), (4.0,)))

if __name__ == "__main__":
    print(len(items), "configs", flush=True)
    h.run_many(items, workers=11, log_every=50, out_path=sys.argv[1])
```

`stage_b2.py`

```python
"""Stage B2: slower regime filters (15m htf_confirm, incl. close above a long SMA), 60 days of warm-up for all."""
import copy
import sys

import h
from cfgs import insert_before, setp

B = h.base()
B["periods"]["warmup_days"] = 60
items = [("v1@60", B, (4.0,)), ("nochop50@60", setp(B, "nochop", ema=50), (4.0,))]
for f, s in [(1, 96), (1, 192), (1, 384), (1, 960), (1, 1920), (24, 96), (48, 192), (96, 384), (96, 960),
             (192, 960), (192, 1920), (480, 1920), (20, 100), (30, 75), (50, 200)]:
    for nc in [20, 50]:
        c = insert_before(B, "time_filter", "htf_confirm", {"fast": f, "slow": s})
        if nc != 20:
            c = setp(c, "nochop", ema=nc)
        items.append((f"htf={f}/{s}|nochop.ema={nc}", c, (4.0,)))

if __name__ == "__main__":
    print(len(items), "configs", flush=True)
    h.run_many(items, workers=11, log_every=8, out_path=sys.argv[1])
```

`stage_c.py`

```python
"""Stage C: joint grid over the dimensions that moved results in stages A and B."""
import itertools
import sys

import h
from cfgs import insert_before, setp

B = h.base()
NOCHOP = [(20, 40, 25), (30, 40, 25), (40, 40, 24), (40, 40, 25), (40, 40, 26), (50, 40, 26)]
HTF = [None, (20, 100), (24, 96), (30, 75), (50, 200)]
SHOCK = [("abs", 0.007), ("abs", 0.01), ("sigma", 8.0)]
SIZE = [("v1", {}), ("f30", {"ema_fast": 30}), ("k05", {"strong_k": 0.05})]
EXIT = [None, ("no_recovery_exit", {"bar_n": 48, "min_ret": -0.005}),
        ("rolling_max_exit", {"window_bars": 48, "min_bars": 96, "min_peak_ret": 0.002}),
        ("profit_milestone", {"bar_n": 96, "milestone_ret": 0.003})]
SEPK = [0.07, 0.2]


def build(nc, htf, shock, size, ex, sepk):
    c = setp(B, "nochop", ema=nc[0], lookback=nc[1], min_closes=nc[2])
    c = setp(c, "ema_sep", sep_k=sepk)
    if htf:
        c = insert_before(c, "time_filter", "htf_confirm", {"fast": htf[0], "slow": htf[1]})
    if shock[0] == "abs":
        c = setp(c, "shock_exit", shock_exit_abs_ret=shock[1])
    else:
        c = setp(c, "shock_exit", shock_exit_abs_ret=0.0, shock_exit_sigma_k=shock[1])
    c = setp(c, "ema_strength_sizing", **size[1])
    if ex:
        c = insert_before(c, None, ex[0], ex[1])
    return c


def key(nc, htf, shock, size, ex, sepk):
    return (f"nc={nc[0]}/{nc[1]}/{nc[2]}|htf={htf[0] if htf else 0}/{htf[1] if htf else 0}|shock={shock[0]}{shock[1]}"
            f"|size={size[0]}|exit={ex[0] if ex else 'none'}|sepk={sepk}")


items = [(key(*combo), build(*combo), (4.0,)) for combo in itertools.product(NOCHOP, HTF, SHOCK, SIZE, EXIT, SEPK)]

if __name__ == "__main__":
    print(len(items), "configs", flush=True)
    h.run_many(items, workers=11, log_every=200, out_path=sys.argv[1])
```

</details>

<details>
<summary>C1, its neighbourhood and the factorial (real and mirrored gold)</summary>

`finalists.py`

```python
"""Finalists from stage C, and the parameters their neighbourhoods move (step = the search grids' spacing)."""
import h
from cfgs import setp

SPECS = [
    ("nochop", "ema", 10), ("nochop", "min_closes", 1), ("nochop", "lookback", 10),
    ("ema_sep", "sep_k", 0.05), ("ema_sep", "ema_fast", 10), ("ema_sep", "ema_slow", 50), ("ema_sep", "atr_n", 6),
    ("ema_strength_sizing", "ema_fast", 10), ("ema_strength_sizing", "ema_slow", 50),
    ("ema_strength_sizing", "strong_k", 0.05),
    ("shock_exit", "shock_exit_abs_ret", 0.002),
    ("trend", "fast", 5), ("trend", "slow", 10),
]


def c1():
    c = setp(h.base(), "nochop", ema=40)
    c = setp(c, "ema_sep", sep_k=0.2)
    c = setp(c, "shock_exit", shock_exit_abs_ret=0.01)
    c = setp(c, "ema_strength_sizing", ema_fast=30)
    return c, SPECS


def c2():  # C1 with a sigma shock exit instead of the fixed 1%
    c, _ = c1()
    c = setp(c, "shock_exit", shock_exit_abs_ret=0.0, shock_exit_sigma_k=8.0)
    specs = [s for s in SPECS if s[1] != "shock_exit_abs_ret"] + [("shock_exit", "shock_exit_sigma_k", 1.0)]
    return c, specs


def v1():
    return h.base(), SPECS


FINALISTS = {"c1": c1, "c2": c2, "v1": v1}
```

`stress.py`

```python
"""Stress tests for finalists: one-step neighbours, real slippage runs, years.

Usage: python stress.py <name> (finalists defined in finalists.py)
"""
import copy
import json
import sys

import h
from finalists import FINALISTS


def gate(cfg, name):
    return next(g for g in cfg["pipeline"] if g["gate"] == name)


def neighbours(cfg, specs):
    """specs: [(gate or 'trend', param, step)]; each parameter moved one step either way, alone."""
    out = []
    for g, p, step in specs:
        for sgn in (-1, 1):
            c = copy.deepcopy(cfg)
            d = c["trend"] if g == "trend" else gate(c, g)["params"]
            v = d[p] + sgn * step
            d[p] = round(v, 6) if isinstance(step, float) else int(v)
            if g == "nochop" and p == "lookback":  # keep the share of closes
                share = gate(cfg, "nochop")["params"]["min_closes"] / gate(cfg, "nochop")["params"]["lookback"]
                d["min_closes"] = round(share * d["lookback"])
            out.append((f"{g}.{p}{'+' if sgn > 0 else '-'}{step}", c, (4.0,)))
    return out


if __name__ == "__main__":
    name = sys.argv[1]
    cfg, specs = FINALISTS[name]()
    items = [("centre", cfg, (4.0, 14.0, 24.0))] + neighbours(cfg, specs)
    print(len(items), "configs", flush=True)
    h.run_many(items, workers=11, log_every=10, out_path=f"stress_{name}.json")
```

`stage_d.py`

```python
"""Stage D: every on/off combination of C1's four changes from v1."""
import itertools, sys
import h
from cfgs import setp
B = h.base()
CH = [("nochop", {"ema": 40}), ("ema_sep", {"sep_k": 0.2}), ("shock_exit", {"shock_exit_abs_ret": 0.01}),
      ("ema_strength_sizing", {"ema_fast": 30})]
items = []
for on in itertools.product([0, 1], repeat=4):
    c = B
    for flag, (g, kw) in zip(on, CH):
        if flag:
            c = setp(c, g, **kw)
    items.append(("".join(map(str, on)), c, (4.0,)))
if __name__ == "__main__":
    h.run_many(items, workers=11, log_every=16, out_path=sys.argv[1])
```

`hm.py`

```python
"""Harness on mirrored gold (temp): patches h._prepared at import, so worker processes mirror too."""
import sys
sys.path.insert(0, "<scripts>")
import h
from quantlab import rnd

_orig = h._prepared


def _mirrored(cfg):
    key = ("mirror", h.data_spec(cfg, h._PERIODS))
    if key not in h._CACHE:
        h._CACHE[key] = [rnd.mirror_period(p) for p in _orig(cfg)]
    return h._CACHE[key]


h._prepared = _mirrored


def job(item):
    return h._job(item)
```

`stage_d_mirror.py`

```python
"""Stage D on mirrored gold: the same 16 combinations, with each period's prices mirrored (rnd.mirror_period)."""
import sys
sys.path.insert(0, "<scripts>")
import json
import h
from quantlab import rnd
from stage_d import items

_orig = h._prepared
def _mirrored(cfg):
    key = ("mirror", id(_orig))
    if key not in h._CACHE:
        h._CACHE[key] = [rnd.mirror_period(p) for p in _orig(cfg)]
    return h._CACHE[key]
h._prepared = _mirrored

if __name__ == "__main__":
    out = {}  # saved to d_mirror.json
    for k, cfg, spreads in items:
        r = h.evaluate(cfg, spreads)
        out[k] = r
        a, b = r[4.0]["2020-2022"], r[4.0]["2023-2025"]
        json.dump(out, open(h.SCRATCH + '/d_mirror.json', 'w'))
        print(f"{k}  {a['ret']:7.2f}% ({a['dd']:6.2f}) {a['sh']:5.2f} | {b['ret']:7.2f}% ({b['dd']:6.2f}) {b['sh']:5.2f}", flush=True)
```

`stage_c_mirror.py`

```python
"""Stage C's configs that meet all four conditions on real gold, rerun on mirrored gold."""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "<scripts>")
import hm, h
from show import rows
from stage_c import items

if __name__ == "__main__":
    passers = {r["key"] for _, r, _ in rows(os.path.join(h.SCRATCH, "c.json")) if r and r["flags"] == "xxxx"}
    todo = [it for it in items if it[0] in passers] + [("v1", h.base(), (4.0,))]
    print(len(todo), "configs", flush=True)
    out, t0 = {}, time.time()
    with ProcessPoolExecutor(max_workers=11) as ex:
        for i, (k, r, err, _) in enumerate(ex.map(hm.job, todo), 1):
            out[k] = r if err is None else {"error": err}
            if i % 100 == 0:
                print(i, f"{time.time() - t0:.0f}s", flush=True)
    json.dump(out, open(os.path.join(h.SCRATCH, "c_mirror.json"), "w"))
```

</details>

<details>
<summary>Tables, agreement between periods, and the raw files</summary>

`show.py`

```python
"""Print a results file as a table, with the four conditions against v1."""
import json
import sys

# v1 (the frozen stamp) at configured costs, unrounded: the thresholds of conditions 1 and 3
V1 = {"s1": 0.5970463189210267, "s2": 2.127941668506176, "tot": 393.36096721298486}


def rows(path):
    d = json.load(open(path))
    out = []
    for k, r in d.items():
        if r is None or "error" in r:
            out.append((k, None, r))
            continue
        a, b = r["4.0"]["2020-2022"], r["4.0"]["2023-2025"]
        sl = r.get("14.0")
        row = dict(key=k, r1=a["ret"], d1=a["dd"], s1=a["sh"], r2=b["ret"], d2=b["dd"], s2=b["sh"],
                   tot=a["ret"] + b["ret"], t1=a["trades"], t2=b["trades"],
                   years={**a["years"], **b["years"]})
        if sl:
            row["sl1"], row["sl2"] = sl["2020-2022"]["ret"], sl["2023-2025"]["ret"]
        elif "turn_oz" in a:  # net is linear in slippage: +$0.10/oz per side costs turnover/100 %
            row["sl1"], row["sl2"] = a["ret"] - a["turn_oz"] / 100, b["ret"] - b["turn_oz"] / 100
        c1 = row["s1"] > V1["s1"] and row["s2"] > V1["s2"]
        c2 = row["d1"] >= -20 and row["d2"] >= -20
        c3 = row["tot"] >= V1["tot"]
        c4 = (row.get("sl1", 1) > 0) and (row.get("sl2", 1) > 0)
        row["flags"] = "".join("x" if c else "." for c in (c1, c2, c3, c4))
        row["neg_years"] = sum(v <= 0 for v in row["years"].values())
        row["warn"] = len(r.get("warnings", []))
        out.append((k, row, None))
    return out


def fmt(row):
    return (f"{row['key']:<34} {row['r1']:7.1f} ({row['d1']:6.1f}) {row['s1']:5.2f} | {row['r2']:7.1f} ({row['d2']:6.1f})"
            f" {row['s2']:5.2f} | tot {row['tot']:6.1f} | tr {row['t1']:4d}/{row['t2']:4d} | slip {row.get('sl1', 0):6.1f}"
            f" {row.get('sl2', 0):6.1f} | {row['flags']} neg{row['neg_years']}" + (f" warn{row['warn']}" if row["warn"] else ""))


if __name__ == "__main__":
    sort = sys.argv[2] if len(sys.argv) > 2 else None
    rs = rows(sys.argv[1])
    for k, row, err in rs:
        if row is None:
            print(k, "ERROR", err)
    good = [r for _, r, _ in rs if r]
    flt = sys.argv[4] if len(sys.argv) > 4 else None
    if flt:
        good = [r for r in good if flt in r["key"]]
    if sort:
        keys = {"minsh": lambda r: -min(r["s1"], r["s2"]), "rel": lambda r: -min(r["s1"] / V1["s1"], r["s2"] / V1["s2"]),
                "sumsh": lambda r: -(r["s1"] + r["s2"])}
        good.sort(key=keys.get(sort, lambda r: -r[sort]))
    n = int(sys.argv[3]) if len(sys.argv) > 3 else len(good)
    for r in good[:n]:
        print(fmt(r))
```

`agree.py`

```python
"""Do the two periods agree? Rank correlation of Sharpe across configs, and the configs in both top 10%."""
import sys

import numpy as np

from show import fmt, rows


def spearman(x, y):
    rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
    return float(np.corrcoef(rx, ry)[0, 1])


if __name__ == "__main__":
    good = [r for _, r, _ in rows(sys.argv[1]) if r]
    flt = sys.argv[2] if len(sys.argv) > 2 else None
    if flt:
        good = [r for r in good if flt in r["key"]]
    s1, s2 = np.array([r["s1"] for r in good]), np.array([r["s2"] for r in good])
    print(f"{len(good)} configs; Spearman of Sharpe across periods: {spearman(s1, s2):+.2f}; "
          f"of return: {spearman([r['r1'] for r in good], [r['r2'] for r in good]):+.2f}")
    q1, q2 = np.quantile(s1, 0.9), np.quantile(s2, 0.9)
    both = [r for r in good if r["s1"] >= q1 and r["s2"] >= q2]
    print(f"top 10% thresholds: Sharpe {q1:.2f} (2020-22), {q2:.2f} (2023-25); in both: {len(both)}")
    for r in sorted(both, key=lambda r: -(r["s1"] + r["s2"])):
        print(fmt(r))
```

`stress_show.py`

```python
import json, sys
import numpy as np
from show import V1, rows, fmt
for name in sys.argv[1:]:
    d = json.load(open(f"stress_{name}.json"))
    c = d["centre"]
    print(f"== {name}: centre at configured / +0.10 / +0.20, by year (USD)")
    for s in ["4.0", "14.0", "24.0"]:
        a, b = c[s]["2020-2022"], c[s]["2023-2025"]
        print(f"  spread {s}: {a['ret']:7.2f}% ({a['dd']:6.2f}) {a['sh']:.2f} | {b['ret']:7.2f}% ({b['dd']:6.2f}) {b['sh']:.2f}")
    yrs = {**c["4.0"]["2020-2022"]["years"], **c["4.0"]["2023-2025"]["years"]}
    print("  years", {k: round(v) for k, v in yrs.items()})
    rs = [r for _, r, _ in rows(f"stress_{name}.json") if r and r["key"] != "centre"]
    for r in rs:
        print("  " + fmt(r))
    med = {k: float(np.median([r[k] for r in rs])) for k in ["s1", "s2", "d1", "d2", "r1", "r2", "tot"]}
    print("  median neighbour:", {k: round(v, 2) for k, v in med.items()},
          "| meets 1 and 2:", med["s1"] > V1["s1"] and med["s2"] > V1["s2"] and med["d1"] >= -20 and med["d2"] >= -20)
    print("  neighbours meeting 1 and 2:", sum(r["flags"][:2] == "xx" for r in rs), "of", len(rs),
          "| all four:", sum(r["flags"] == "xxxx" for r in rs), "| worst s1/s2:", round(min(r["s1"] for r in rs), 2), round(min(r["s2"] for r in rs), 2))
```

`export.py`

```python
"""Write each stage's results as a compact CSV under reports/research/raw/ (temp)."""
import csv, json, shutil
RAW = "<repo>/reports/research/raw/"
COLS = ["key", "period", "spread_per_lot", "return_pct", "maxdd_pct", "sharpe", "trades", "time_long_pct", "turnover_oz",
        "net_2020", "net_2021", "net_2022", "net_2023", "net_2024", "net_2025"]
def export(src, dst):
    d = json.load(open(src))
    with open(RAW + dst, "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLS); n = 0
        for k, r in d.items():
            if r is None or "error" in r:
                continue
            for s, per in r.items():
                if s == "warnings":
                    continue
                for p, x in per.items():
                    ys = [round(x["years"].get(str(y), x["years"].get(y, float("nan"))), 2) if p[:4] <= str(y) <= p[5:] else "" for y in range(2020, 2026)]
                    w.writerow([k, p, s, round(x["ret"], 4), round(x["dd"], 4), round(x["sh"], 4), x.get("trades"),
                                round(x["expo"], 2) if "expo" in x else "", round(x["turn_oz"], 1) if "turn_oz" in x else "", *ys])
            n += 1
    print(dst, n, "configs")
for src, dst in [("a.json", "search_v3_stage_a.csv"), ("b1.json", "search_v3_stage_b1.csv"), ("b2.json", "search_v3_stage_b2.csv"),
                 ("c.json", "search_v3_stage_c.csv"), ("c_mirror.json", "search_v3_stage_c_mirror.csv"), ("d.json", "search_v3_stage_d.csv"),
                 ("d_mirror.json", "search_v3_stage_d_mirror.csv"), ("stress_c1.json", "search_v3_c1_neighbourhood.csv"),
                 ("stress_v1.json", "search_v3_v1_neighbourhood.csv"),
                 ("stress_c2.json", "search_v3_c2_neighbourhood.csv")]:
    export(src, dst)
for src, dst in [("c1_timing.json", "search_v3_c1_timing.json"), ("c1_timing_mirror.json", "search_v3_c1_timing_mirror.json"),
                 ("v1_timing.json", "search_v3_v1_timing.json"), ("v1_timing_mirror.json", "search_v3_v1_timing_mirror.json"),
                 ("c1_run.json", "search_v3_c1_run.json")]:
    shutil.copy(src, RAW + dst)
```

</details>
