# Do the filters pick better bars while the crossover is long?

18 December 2026 · Phase B2 · XAUUSD · 1 oz · [Phase A/B](core_filters.md)

## What was known before B2

Phase B had already reported each year's selection. Their unrounded sums give B2's observed
$241 and $691 for the pair. I chose the pair as the primary comparison after seeing that it
had the largest selection in both periods. Phase B had judged the filters individually.
The new evidence here is the distribution of random rotations within crossover longs.
I wrote the rule below before running those rotations, without a separate timestamp.

## B2 decision rule

The hypothesis is that both filters together avoid enough reversals during crossover longs to
beat equally long exposure placed at random within those opportunities. The alternative is that
the result is ordinary for a clustered subset of that exposure. This follow-up uses the same
tuning years and was motivated by Phase B. It cannot validate the original choice of settings.

- Use the three unchanged study configs and the EMA 30/110 baseline. In each calendar year keep
  only price intervals entered with the crossover already long. Rotate the filtered 0/1 sequence
  on those intervals, with the same offsets for all variants. This fixes annual exposure and
  preserves runs on that compressed sequence. Flat crossover gaps can split real trades.
- Primary measure, in dollars, is gross selection summed across years. In each year subtract
  the share of eligible intervals kept times crossover gross from filtered gross. Rank the
  observed sum against 10,000 independent combinations of annual offsets (seed 42, ties count
  against the filter). Evaluate 2020–22 and 2023–25 separately.
- Carry the pair alongside the crossover into independent testing only if it reaches the 95th
  percentile in both periods. Otherwise keep the crossover as the primary research baseline.
  The single filters, quarterly rotations and cost breakdown are diagnostics only. No changes
  to v1, no holdouts and no retuning.

## Results

The pair beat **90.98%** of rotations in 2020–22 and **98.41%** in 2023–25. Only the later period
clears 95%. Keep the crossover as the primary research baseline. Neither single filter clears
95% in either period. These are ranks on previously tuned data, not probabilities of an edge.

| Filter | Period | Gross selection | 95th percentile in USD | Annual rank | Quarterly rank |
|---|---|---:|---:|---:|---:|
| EMA separation | 2020–22 | +$143 | $311 | 79.14 | 69.65 |
| No-chop | 2020–22 | +$202 | $284 | 88.69 | 84.15 |
| **Both** | **2020–22** | **+$241** | **$306** | **90.98** | **84.81** |
| EMA separation | 2023–25 | +$364 | $446 | 91.64 | 85.61 |
| No-chop | 2023–25 | +$389 | $422 | 93.67 | 90.80 |
| **Both** | **2023–25** | **+$691** | **$480** | **98.41** | **96.85** |

In 2023–25 the pair kept 60,536 of 117,454 eligible intervals. It earned $1,820 gross
against $1,130 expected at the same annual exposure. The advantage survives matching exposure
within each quarter. In 2020–22 it earned $300 against $59, inside the range of ordinary
rotations. These comparisons cannot isolate the cause, such as avoiding reversals.

Phase B allowed shifts into flat intervals and ranked the pair's gate increment at 88.2 and
88.9. B2 asks a different question. Its dollar amounts also differ from Phase B's $248 and
$772 because B2 matches the share held **each year** instead of once per three-year period.

## Time since entry (follow-up diagnostic)

The rotations match how much the filters hold each year, but they move positions between
early and late parts of crossover trades. The pair disproportionately holds the later bars.
In 2023–25 those bars also earned more on average.

| Five-minute bars since crossover entry | 0–11 | 12–35 | 36–71 | 72–143 | 144+ |
|---|---:|---:|---:|---:|---:|
| Share kept in 2023–25 | 8% | 13% | 33% | 66% | 88% |
| Crossover gross per 100 bars | $0.50 | $0.66 | $1.47 | $2.22 | $2.54 |

Count observed bars from the executed crossover entry, excluding market closures. Within each
bucket, multiply crossover gross by the share kept. Summing gives expected gross for random
selection with the same time-in-trade profile. Phase B pools each three-year period.
For B2, calculate the bucket shares within each year and sum the results. The increase
over each original random mean is the amount associated with the profile.

| Comparison | Period | Gross selection | Associated with time in trade | Remaining within buckets |
|---|---|---:|---:|---:|
| Phase B, pooled | 2020–22 | $248 | $135 | $113 |
| Phase B, pooled | 2023–25 | $772 | $280 | $492 |
| B2, annual | 2020–22 | $241 | $132 | $109 |
| B2, annual | 2023–25 | $691 | $238 | $453 |

This breakdown is descriptive. A simple entry delay could explain some of the gain. The
remainder can still reflect differences within buckets or the particular sample. The 98.41
rank applies to the original comparison only. We have no rank after matching time in trade.

## Costs and limits

| Both filters | Actual sides | Mean random sides | Actual costs | Mean random costs |
|---|---:|---:|---:|---:|
| 2020–22 | 983 | 1,917 | $98 | $166 |
| 2023–25 | 1,020 | 2,003 | $221 | $275 |

A side is a 1 oz purchase or sale. Rotations cross more gaps where the crossover is flat,
inflating turnover and shortening holding times. Turnover rises to about 1.9–2.0 times
the observed level for the pair, 1.9 times for no-chop and 1.3 times for EMA separation.
The gross test excludes fees, spread and swap. Cost differences are confounded by turnover.

Random costs are expectations over all annual rotations. Each held interval pays its actual
rollover charge with the year's retention probability. Expected sides count entries and
exits on the original timeline, preserving the observed terminal position. Random paths
are accounting comparisons with no margin simulation. They are not executable strategies.

## Reproduction

[Six rows of results](raw/core_conditional.csv) · code `84596f8` · prices `70519237b93a` ·
calendar and rates `ab886828771b`. The loader flagged nine missing weekdays (possible closures)
and seven intraday gaps. All variants used the same prices. Annual selection reconciles to
the saved Phase B results.

<details>
<summary>Rerun from the repo root with the project Python environment</summary>

This regenerates the CSV and prints the time-in-trade diagnostic run on `3370a56`.
The snippet uses private helpers in `rnd.py`. Use that revision if their signatures change.
The RNG draws annual then quarterly offsets in each period.

```python
from pathlib import Path
import json
import numpy as np
import pandas as pd
from quantlab import rnd
from quantlab.baselines import run_baseline
from quantlab.engine.metrics import shifted_timing

raw = Path("reports/research/raw")
names = {"ema_sep": "core_ema_sep", "nochop": "core_nochop", "both": "core"}
cfg = {k: rnd._load_config(f"src/quantlab/configs/studies/{v}.yaml") for k, v in names.items()}
core = cfg["both"]
prepared = rnd.prepare_periods(core, rnd._tuning_periods(core, with_holdout=[]))
details = rnd._run_details(core, [prepared])
print(details)
base = run_baseline("ma_crossover", core, prepared=prepared)
runs = {k: rnd.run_config_periods(v, prepared=prepared) for k, v in cfg.items()}
bt = rnd.backtest_config(core)
side = (bt.fee_per_lot + bt.spread_per_lot) / bt.contract_size_per_lot
rng = np.random.default_rng(42)
rows = []
for p in prepared:
    b = base[p.name]
    ix = np.flatnonzero(b.contract_units.to_numpy()[:-1])
    assert (b.contract_units.iloc[ix] == 1).all() and ix[0] > 0
    moves = np.diff(p.prices.loc[b.index].to_numpy())[ix]
    ends = b.index[ix + 1]
    year = ends.year.to_numpy()
    mask = pd.DataFrame()
    for k, frames in runs.items():
        f = frames[p.name]
        assert f.index.equals(b.index) and f.contract_units.isin([0, 1]).all()
        assert (f.contract_units <= b.contract_units).all()
        mask[k] = f.contract_units.to_numpy()[ix]
    annual = shifted_timing(mask, moves, year, 10000, rng)
    quarter = shifted_timing(mask, moves, 10 * year + ends.quarter, 10000, rng)
    # Age at the start of each eligible interval. Only a new crossover entry resets it.
    start = np.maximum.accumulate(np.where(np.diff(ix, prepend=-2) > 1, ix, 0))
    age = np.digitize(ix - start, [12, 36, 72, 144])
    keep = mask["both"].to_numpy()
    for label, block in [("pooled", np.zeros_like(year)), ("annual", year)]:
        group = 5 * (block - block.min()) + age
        share = np.bincount(group, weights=keep) / np.bincount(group)
        if label == "pooled":
            print(p.name, "kept %", 100 * share, "gross/100", 100 * np.bincount(age, moves) / np.bincount(age))
        total = (keep - keep.mean()) @ moves if label == "pooled" else annual["total"]["both"]["actual"]
        remaining = (keep - share[group]) @ moves
        print(p.name, label, "total, age, within", total, total - remaining, remaining)
    for k in names:
        f = runs[k][p.name]
        saved = json.loads((raw / (names[k] + "_timing.json")).read_text())
        assert saved["run"]["config_sha256"] == rnd._config_hash(cfg[k])
        assert saved["run"]["data_sha256"] == details["data_sha256"]
        windows = saved["periods"][p.name]["windows"]
        s = annual["total"][k]
        x = mask[k].to_numpy()
        q = np.empty(len(x))
        adjacent = np.diff(ix) == 1
        # Probability of holding both neighbours under a uniform rotation within a year.
        joint = np.zeros(len(x) - 1)
        for y in np.unique(year):
            m = year == y
            z = x[m]
            q[m] = z.mean()
            joint[m[1:] & m[:-1]] = (z * np.roll(z, 1)).mean()
            w = windows[str(y)]
            delta = w["strategy"]["gross_pnl"] - z.mean() * w["MA crossover"]["gross_pnl"]
            assert abs(annual[str(y)][k]["actual"] - delta) < 1e-6
        cross = year[1:] != year[:-1]
        joint[cross] = (q[1:] * q[:-1])[cross]
        # Two sides per run. Match the engine's last position, including open ends.
        terminal = f.contract_units.iloc[-1]
        last = q[-1] if ix[-1] == len(b) - 2 else 0
        sides = 2 * (x.sum() - joint[adjacent].sum()) + terminal * (1 - 2 * last)
        swap = q @ b.swap.to_numpy()[ix + 1]
        gross = x @ moves
        costs = f.costs.sum() + f.swap.sum()
        assert abs(gross - q @ moves - s["actual"]) < 2e-6
        assert abs(gross - costs - windows["total"]["strategy"]["net_pnl"]) < 1e-6
        rows.append(dict(period=p.name, filters=k, kept=int(x.sum()), eligible=len(x),
                         gross=gross, mean_random_gross=q @ moves, selection=s["actual"],
                         median=s["median"], p05=s["p5"], p95=s["p95"], rank=s["percentile"],
                         quarterly_rank=quarter["total"][k]["percentile"],
                         actual_sides=f.costs.sum()/side, mean_random_sides=sides,
                         actual_swap=f.swap.sum(), mean_random_swap=swap, actual_costs=costs,
                         mean_random_costs=sides*side+swap))
out = pd.DataFrame(rows)
print(out.round(3).to_string(index=False))
out.to_csv(raw / "core_conditional.csv", index=False, float_format="%.6f", lineterminator="\n")
```

</details>
