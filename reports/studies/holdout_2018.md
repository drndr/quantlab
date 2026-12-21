# v6 and v4 on 2018, a new untouched year

21 December 2026 · XAUUSD · frozen `trend_based_gates_v6.yaml`, then `trend_based_gates_v4.yaml` · at the user's request

2018 had never been downloaded, so no version or setting was chosen with it. It is a quiet year for gold
(about $1,160 to $1,370, ending 1.6% down), unlike the strong, volatile markets of 2020–26. The v6 stamp ran
unchanged, from $1,000, with the usual 21-day warm-up and configured costs. Only an in-memory copy of the
config gets a 2018 period. v4 was run afterwards (last section), so 2018 has now compared v4 and v6; no other
version has been run on it.

## Result

| 2018 | Return | Max drawdown | Sharpe (95% CI) |
|---|---|---|---|
| v6 | −14.60% | −18.33% | −1.31 (−3.13 to 0.11) |
| Buy & hold, no costs | −1.59% | −14.93% | −0.23 |

| 2018 | Gross | Costs + swap | Net | Trades |
|---|---:|---:|---:|---:|
| Q1 | +$30.40 | $21.26 | +$9.14 | 57 |
| Q2 | −$68.46 | $13.26 | −$81.73 | 36 |
| Q3 | −$38.76 | $16.97 | −$55.73 | 43 |
| Q4 | +$9.40 | $27.11 | −$17.72 | 72 |
| Year | −$67.43 | $78.62 | −$146.04 | 208 |

- Net −$146.04 = gross −$67.43, commission and spread $62.40, swap $16.22. Long 20.5% of the time.
- The drawdown is still open at the year's last close: equity $853.96, lowest $853.30.
- Gross lost $107.22 in Q2–Q3, as gold slid from its January high to its August low, and gained $9.40 in Q4,
  when gold rose $91/oz.
- Costs weigh more at 2018's prices: $0.15/oz round trip is about 1.2 bp at $1,270, against 0.35 bp at $4,300.

## v4, run afterwards

v6 is v4 plus `clock_block`, flat across 10:25–10:35 London (the LBMA AM auction), so the pair tests that window on a
year in which it wasn't found.

| 2018 | Return | Max drawdown | Sharpe (95% CI) | Gross | Costs + swap | Trades |
|---|---|---|---|---:|---:|---:|
| v4 | −13.50% | −18.12% | −1.24 (−3.04 to 0.20) | −$71.66 | $63.32 | 157 |
| v6 | −14.60% | −18.33% | −1.31 (−3.13 to 0.11) | −$67.43 | $78.62 | 208 |

| v4 by quarter | Gross | Costs + swap | Net | Trades |
|---|---:|---:|---:|---:|
| Q1 | +$42.56 | $16.76 | +$25.79 | 42 |
| Q2 | −$69.69 | $11.46 | −$81.16 | 30 |
| Q3 | −$35.63 | $13.97 | −$49.60 | 33 |
| Q4 | −$8.90 | $21.11 | −$30.01 | 52 |

- v4 was long through the window (bars closing 10:30 and 10:35 London) on 52 days and lost $4.23 gross there,
  a mean −0.38 bp a day (gold's return over the window on those days), negative on 51.9% of them. That is the
  ninth gross loss in nine years, but far smaller than v6's $15.30 of extra commission and spread, so v6 ends
  $11.07 behind v4, as in 2019 ($6.57 behind).
- v6's gross is better than v4's by exactly the window's $4.23; the rest of the difference is costs.
- Both lost in the same quarters, so the 2018 loss belongs to the core strategy, not the window.

## Data

- `quantlab-download --symbols XAUUSD --start 2017-12-11 --end 2018-12-10` (Dukascopy candles; 11–31 December
  2018 were already local). 365 days, no errors. The 5m bars miss one weekday, 30 March (Good Friday), and have
  three 15-minute gaps (19 February, 29 April, 26 September). The longer gaps are US-holiday early closes and the
  daily break.
- FOMC calendar: the 13 December 2017 statement and the eight 2018 statements, all 2:00 p.m. New York, from each
  press release on federalreserve.gov.
- Fed funds (FRED DFF) from 1 December 2017. The rows already in the file are unchanged.
- Adding the 19 December 2018 FOMC window doesn't change the 2019 holdout: no version was long during it, so
  positions on the 2019 warm-up bars are identical under the old and new calendar. The tuning periods reproduce.

## Reproduction

From the repo root, venv active. Commit `977e93e` plus the extended calendar and rates; calendar+rates
`e1a199bad715`. `holdout_2018.py` (v6):

```python
import datetime as dt
import tempfile
import warnings
from pathlib import Path

import pandas as pd
import yaml

from quantlab.pipeline import run_config_periods
from quantlab.rnd import main

stamp = Path("src/quantlab/configs/research/trend_based_gates_v6.yaml")
cfg = yaml.safe_load(stamp.read_text(encoding="utf-8"))

# Summary: the stamp with a 2018 holdout added in memory only, then buy & hold on the same periods.
run_cfg = {**cfg, "periods": {**cfg["periods"], "holdout": [*cfg["periods"]["holdout"],
                                                            {"name": "2018", "start": "2018-01-01", "end": "2018-12-31"}]}}
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d) / "v6_with_2018.yaml"
    tmp.write_text(yaml.safe_dump(run_cfg, sort_keys=False), encoding="utf-8")
    for extra in ([], ["--baseline", "buy_and_hold"]):
        main(["run", "--config", str(tmp), "--with-holdout", "2018", "--format", "text", *extra])

# Breakdown by quarter.
warnings.simplefilter("ignore")
df = run_config_periods(cfg, [("2018", dt.date(2018, 1, 1), dt.date(2018, 12, 31))])["2018"]
gross = df["pnl"] + df["costs"] + df["swap"]
held = df["contract_units"] > 0
entries = held & ~held.shift(1, fill_value=False)
q = df.index.tz_convert(None).to_period("Q")
print(pd.DataFrame({"gross": gross.groupby(q).sum(), "costs+swap": (df["costs"] + df["swap"]).groupby(q).sum(),
                    "net": df["pnl"].groupby(q).sum(), "trades": entries.groupby(q).sum()}).round(2))
```

`holdout_2018_v4.py` (v4, and its comparison with v6):

```python
import datetime as dt
import tempfile
import warnings
from pathlib import Path

import pandas as pd
import yaml

from quantlab.pipeline import run_config_periods
from quantlab.rnd import main

STAMPS = Path("src/quantlab/configs/research")
P2018 = {"name": "2018", "start": "2018-01-01", "end": "2018-12-31"}


def load(name: str) -> dict:
    return yaml.safe_load((STAMPS / f"{name}.yaml").read_text(encoding="utf-8"))


# Summary for v4 through the CLI: the stamp with a 2018 holdout added in memory only.
cfg = load("trend_based_gates_v4")
run_cfg = {**cfg, "periods": {**cfg["periods"], "holdout": [*cfg["periods"]["holdout"], P2018]}}
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d) / "v4_with_2018.yaml"
    tmp.write_text(yaml.safe_dump(run_cfg, sort_keys=False), encoding="utf-8")
    main(["run", "--config", str(tmp), "--with-holdout", "2018", "--format", "text"])

warnings.simplefilter("ignore")
period = [("2018", dt.date(2018, 1, 1), dt.date(2018, 12, 31))]
runs = {v: run_config_periods(load(f"trend_based_gates_{v}"), period)["2018"] for v in ("v4", "v6")}

for v, df in runs.items():
    gross = df["pnl"] + df["costs"] + df["swap"]
    held = df["contract_units"] > 0
    entries = held & ~held.shift(1, fill_value=False)
    print(f"\n{v}: net ${df['pnl'].sum():.2f} = gross ${gross.sum():.2f} - costs ${df['costs'].sum():.2f} "
          f"- swap ${df['swap'].sum():.2f}; trades {int(entries.sum())}; time long {held.mean():.1%}; "
          f"lowest equity ${df['equity'].min():.2f}")
    q = df.index.tz_convert(None).to_period("Q")
    print(pd.DataFrame({"gross": gross.groupby(q).sum(), "costs+swap": (df["costs"] + df["swap"]).groupby(q).sum(),
                        "net": df["pnl"].groupby(q).sum(), "trades": entries.groupby(q).sum()}).round(2).to_string())

# v4's gross P&L on the bars closing 10:30 and 10:35 London (the time v6 is flat), weekdays.
v4 = runs["v4"]
london = v4.index.tz_convert("Europe/London")
in_window = london.strftime("%H:%M").isin(["10:30", "10:35"]) & (london.weekday < 5)
held_before = v4["contract_units"].shift(1, fill_value=0.0) > 0
bars = in_window & held_before.to_numpy()
gross_v4 = (v4["pnl"] + v4["costs"] + v4["swap"])[bars]
days = pd.Series(gross_v4.values, index=london[bars].date).groupby(level=0).sum()
print(f"\nv4 inside 10:25-10:35 London: held on {len(days)} days, gross ${days.sum():.2f}, "
      f"{(days < 0).mean():.1%} of those days negative")
d = runs["v6"]["pnl"].sum() - v4["pnl"].sum()
print(f"v6 - v4: net ${d:.2f}; extra costs ${runs['v6']['costs'].sum() - v4['costs'].sum():.2f}")
```
