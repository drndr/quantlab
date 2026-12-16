# Which trades deepened the v1 drawdown?

16 December 2026 · XAUUSD · [v1](../../src/quantlab/configs/research/trend_based_gates_v1.yaml) · [Changed trades (CSV)](raw/v1_nochop_concentration.csv)

**23 closes admitted a series of losing trades. At 27, a few late entries in April 2022 mattered most.**
Only `nochop.min_closes` varies. The reference is 25 closes at base costs. All dollar differences below
are variant minus reference over identical timestamps. Negative values mean the variant did worse.

## Two different declines in 2020–22

| | 23 vs 25 | 27 vs 25 |
|---|---:|---:|
| Variant peak (UTC) | 2020-08-18 13:45 | 2022-03-08 17:00 |
| Variant trough (UTC) | 2022-02-04 21:45 | 2022-09-29 18:20 |
| Variant maximum drawdown | −23.61% | −21.68% |
| Variant net P&L | −$385.40 | −$333.96 |
| 25 over the same dates | −$260.23 | −$248.74 |
| **Net difference** | **−$125.17** | **−$85.22** |
| Worse groups | 94 (−$400.58) | 28 (−$184.92) |
| Better groups | 77 (+$275.41) | 27 (+$99.70) |
| Worst five as a share of all adverse differences | 27.1% | 52.4% |
| Net difference excluding five worst and five best | −$104.79 | −$32.45 |
| Worst calendar month | May 2021 (−$80.86) | April 2022 (−$71.40) |
| Net difference outside that month | −$44.31 | −$13.83 |

**23 closes.** The 26 trades taken only by 23 lost $196.92 net. There were 25 losers and one winner
across 14 entry months. Even the remaining 21 lost $88.89 after removing the five worst of those 26.
Changes to trades where both runs participated earned back $71.75. The worst individual difference
was a $37.75 loss on 19 May 2021. Whether 25 eventually joined a trade was only known in hindsight.

**27 closes.** During 25's worst decline, 27 actually did $10.53 better. Its own worst decline came
later. There, 27 avoided 13 trades for a gain of about $63, lost $10.12 on one trade taken only by 27,
and fell $138.14 behind on overlapping trades. In 32 overlapping groups it entered later than 25.
On 12 April it entered at 16:20 UTC instead of 12:00. A $16.80 winner for 25 became an $18.82 loss
for 27. The 14–18 April group cost another $23.28 relative to 25.

## Did a few trades decide the 20% limit?

Replace the variant's bar P&L with 25's for the worst groups, one group at a time, then recompute
maximum drawdown over all of 2020–22. Both runs were flat before each
selected group and flat again at its end. This accounting exercise uses hindsight and does not simulate a tradable filter.

| Groups replaced | None | Worst one | Worst two | Worst three |
|---|---:|---:|---:|---:|
| 23 closes | −23.61% | −21.30% | −20.05% | −18.84% |
| 27 closes | −21.68% | −19.37% | −17.86% | −17.39% |

In **2023–25**, 23, 25 and 27 all met the cap (−14.48%, −14.97%, −15.31%).
Over 25's worst decline, 23 did $66.23 better and 27 did $36.52 better.
The early ranking did not persist. Keep v1 unchanged.

## Method and reproduction

Match on actual positions. A group begins when either run enters and ends on the first close
when both are flat, including exit costs. This handles split trades and re-entry. Include only P&L
booked after the peak through the trough. Count each changed group once, regardless of trade count.
The CSV contains the 171 and 55 changed groups in each variant's worst early window. Times are UTC.
Costs include commission, spread and swap. Monthly totals use the bar booking time.

Code `c75f3f1`, prices `70519237b93a`, calendar and rates `ab886828771b`. Both variants used the same
bars as 25. The loader flagged nine missing weekdays and seven intraday gaps across the tuning periods,
including possible market closures. Neither early decline contained a flagged intraday gap.

<details>
<summary>Reproduce the CSV and sensitivity checks with the repo's Python environment</summary>

Run the following Python from the repo root. It overwrites the linked CSV.

```python
from copy import deepcopy
from pathlib import Path
import numpy as np
import pandas as pd
from quantlab import rnd
from quantlab.configs.schema import validate_config_dict
from quantlab.engine.metrics import drawdown_episodes, max_drawdown_percent
from quantlab.engine.trades import trade_windows
from quantlab.pipeline import prepare_periods, run_config_periods

cfg = rnd._load_config("src/quantlab/configs/research/trend_based_gates_v1.yaml")
periods = rnd._tuning_periods(cfg, with_holdout=[])
assert [name for name, _, _ in periods] == ["2020-2022", "2023-2025"]
prepared = prepare_periods(cfg, periods)
print(rnd._run_details(cfg, [prepared]))
runs = {}
for k in (25, 23, 27):
    c = deepcopy(cfg)
    assert c["pipeline"][1]["gate"] == "nochop"
    c["pipeline"][1]["params"]["min_closes"] = k
    runs[k] = run_config_periods(validate_config_dict(c), prepared=prepared)

rows = []
for k in (23, 27):
    for name, _, _ in periods:
        base, variant = runs[25][name], runs[k][name]
        assert base.index.equals(variant.index)
        delta = variant.pnl - base.pnl
        for ref in (25, k):
            ep = drawdown_episodes(runs[ref][name].equity, 1)[0]
            p, t = ep["peak"], ep["trough"]
            print(name, k, "vs 25 on", ref, p, t, ep["drawdown_percent"], delta.loc[p:t].iloc[1:].sum())
        if name != "2020-2022":
            continue
        # p and t now belong to the variant's own worst decline.
        a, b = base.loc[p:t], variant.loc[p:t]
        group, _, active = trade_windows(a.position.ne(0) | b.position.ne(0))
        changed = a.contract_units.ne(b.contract_units).groupby(group).any()
        for i, g in group[active].groupby(group[active]):
            if not changed[i]:
                continue
            row = dict(closes=k, start=g.index[0], end=g.index[-1])
            for label, frame in (("base", a), ("variant", b)):
                part = frame.loc[g.index]
                held = part.index[part.position != 0]
                row[label+"_first_long"] = held[0] if len(held) else None
                row[label+"_trades"] = int(trade_windows(part.position)[0].max())
                booked = part.loc[part.index > p]
                row[label+"_net"] = booked.pnl.sum()
                row[label+"_costs"] = (booked.costs + booked.swap).sum()
            row["net_delta"] = row["variant_net"] - row["base_net"]
            row["gross_delta"] = row["net_delta"] + row["variant_costs"] - row["base_costs"]
            rows.append(row)
        tab = pd.DataFrame([r for r in rows if r["closes"] == k])
        d = tab.net_delta
        gap = b.equity.diff().sum() - a.equity.diff().sum()
        assert np.isclose(d.sum(), gap, atol=1e-8, rtol=0)
        print("downside, offsets, worst five, trimmed gap", d[d<0].sum(), d[d>0].sum(),
              d.nsmallest(5).sum(), gap - d.nsmallest(5).sum() - d.nlargest(5).sum())
        print(delta.loc[p:t].iloc[1:].resample("MS").sum())
        adjustment = pd.Series(0., index=variant.index)
        for row in tab.nsmallest(5, "net_delta").itertuples():
            bars = delta.loc[row.start:row.end].index
            assert bars[0] > p and bars[-1] < t
            assert a.loc[bars[-1], "position"] == b.loc[bars[-1], "position"] == 0
            adjustment.loc[bars] = -delta.loc[bars]
            print(row.start, max_drawdown_percent(variant.equity + adjustment.cumsum()))

out = Path("reports/research/raw/v1_nochop_concentration.csv")
pd.DataFrame(rows).to_csv(out, index=False, float_format="%.8f", lineterminator="\n")
```

</details>
