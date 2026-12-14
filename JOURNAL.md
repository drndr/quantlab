# Journal

Research log, newest entry first. Unless stated otherwise, numbers come from
`quantlab-rnd run --config src/quantlab/configs/trend_based/current.yaml` on the tuning periods
(2020–22 and 2023–25), each starting from $1,000; "total" is the sum of the two period returns.
Max drawdown is in brackets.

## Current baseline

`current.yaml` as of `768c834`:

| Period | Return | Max drawdown | Sharpe |
|---|---|---|---|
| 2020–22 | +38.28% | −17.18% | 0.59 |
| 2023–25 | +354.43% | −15.23% | 2.12 |
| **Total** | **392.71%** | | |

## Holdout log

Every time a holdout's results were looked at. The explorer shows both holdouts in every report.

| Date | Holdout | Result | Context |
|---|---|---|---|
| 2026-12-14 | 2019, 2026 | 2019 −6.46% (−22.23%); 2026 +153.49% (−18.27%), data to 13 Dec | User asked, after the timing fix. Previous code: −4.05% / +158.81% |
| 2026-11-25 | 2019 | −1.34% (−20.51%); gold +18.4% | First opening, user asked |
| 2026-11-24 | 2026 | +180.91% | Explaining a mismatch between two explorer reports |
| 2026-11-21 | 2026 | 26 Feb–20 Nov: +56.2%, gold −31.5% | Forward test of February's frozen config |
| Feb 2026 | 2026 | 1 Jan–25 Feb was used in February's selection | See archive |

## Open items

- **Sweeps reuse the base config's prepared data**: sweeping warm-up, periods or symbols gives wrong results.
- **Holdouts are protected by name, not by date**: a tuning period could be stretched into 2026.
- **Unscheduled events get a "before" window** (2019-10-11, the 2020 emergency actions): lookahead.
- **Reports use requested, not executed, positions** when the margin check blocks an entry.
- Small: NaN in the JSON output; random sweeps have no seed; the config's `roots` is ignored;
  missing data days pass silently; Sharpe is annualised with 252 days but there are ~310 daily
  values a year (understates it by ~10%).
- Unused exit gates and `corr` use the previous bar (one bar more than the timing rule); the exits
  measure from the signal price, not the fill price.
- Ideas: one-gate-at-a-time check on 2020–25; buy & hold at matched exposure; cost and delay stress
  tests; dependence on 2025 (62% of 2020–25 profit).

---

## 2026-12-14 · Docs: README, GATES, JOURNAL, AGENTS; February research archived

One journal replaces February's decision bundles and TRADING_INSIGHTS.md. `quantlab-rnd --decision-slug`
removed. February's material moved as is to `archive/2026-02/`. Entries below back-filled from notes.

## 2026-12-14 · Timing fixes · `768c834`

An external review (claims checked on 2020–25) found the shock exit was delayed twice (gate + engine)
and time-filter windows started and ended two bars late. Now: a decision at a bar's close fills at the
next bar's close, and no position is held during a blocked bar.

| | Before | After |
|---|---|---|
| 2020–22 | +43.75% (−17.38%) | +38.28% (−17.18%) |
| 2023–25 | +358.91% (−15.64%) | +354.43% (−15.23%) |
| Total | 402.66% | 392.71% |

- Holdouts (user asked): 2019 −4.05% → −6.46%, 2026 +158.81% → +153.49%. The extra bar had helped in
  all four periods: "wait one bar after a shock" may be real, but should be tested on purpose.
- After the fix: without `shock_exit` 392.13% (2023–25 drawdown −17.38%); without `time_filter`
  359.47% (2023–25 drawdown −24.56%, over the 20% cap).
- Decision: keep the fix. Golden: shock, time-filter and combined cases updated.

## 2026-11-26 · Real costs: IC Markets spread and overnight swap · `6233108`

IC Markets Raw Spread, XAUUSD (checked 2026-11-25): $7 per lot round turn, average spread $0.08, long
swap −$48.97 per lot per night = fed funds (3.88%) + 1.10% a year; Wednesday ×3 assumed. Swap added to
the engine (daily fed funds from FRED + 1.10%), spread $0.07 → $0.08.

| | Before | Spread $0.08 | + swap |
|---|---|---|---|
| 2020–22 | +49.05% | +48.16% | +43.75% (−17.38%) |
| 2023–25 | +386.57% | +385.64% | +358.91% (−15.64%) |
| Total | 435.61% | 433.80% | 402.66% |

- Swap paid: $44 in 2020–22 (near-zero rates), $267 in 2023–25. February's tuning ignored swap.
- Spread stress: 2020–22 breaks the 20% drawdown cap from about $0.21; 2023–25 still makes +341% at $0.56.
- Decision: costs on by default (`costs.swap.enabled`), shown in the explorer and reports. Buy & hold
  runs without costs (gold's price, also for "vs B&H"); the trend and mean-reversion baselines pay all costs.
- Data since: XAUUSD to 2026-12-13, fed funds to 2026-12-10 (3.89% → 4.14% on 10 Dec).

## 2026-11-25 · 2019 as a second holdout · `b309179`

All of 2019 downloaded (no December 2018, so 2019 runs without warm-up). 2019 became a holdout block,
its nine FOMC statements were added to the calendar, and `--with-holdout` now takes holdout names.
First opening: see the holdout log.

## 2026-11-24 · 2019 data gives 2020 its warm-up

With December 2019 available, 2020–22 runs with the full 21-day indicator warm-up:
+48.67% → +49.05%; total 435.24% → 435.61%.

## 2026-11-24 · `--initial-capital` fix · `8279086`

The starting balance reached only the scorer, not the simulation. No change at the default $1,000.
With fixed lots, profit is the same from $250 up; the margin check blocks trades at $150 and below.

## 2026-11-23 · Golden regression redesigned · `a99df61`

Two weeks of XAUUSD (29 Jul–9 Aug 2024), one small case per rule, independent of `current.yaml`.
Replaced February's 2-year golden, which needed silver and euro data.

## 2026-11-22 · FOMC calendar from official sources · `33813d9`

The old calendar used a fixed 19:00 UTC, had no 2020 and missed three meetings. Rebuilt from
federalreserve.gov in New York time (daylight saving handled), with the 2020 emergency actions.

- Total 438.55% → 435.24% (2020–22 +48.67%, 2023–25 +386.57%). Without the FOMC filter: 433.59%.
- Decision: keep the filter. It is nearly neutral on returns; its value is not holding through the statement.

## 2026-11-21 · Shock exit: drops only? (not kept)

Both directions (current) 438.6% · drops only 418.4% · no shock exit 427.6% (before the later fixes).
About 20 shocks happened during trades in six years (11 up, 9 down); up-shock exits work like a
take-profit. Decision: keep both directions; don't fit an "up only" rule to 11 events.

## 2026-11-21 · Revival and research protocol · `f2d6bf6`, `7434200`

Reproduced February's documented results on candle data (2020–22 +50.32% vs +50.23%; 2023–25
+387.37% vs +387.33%). Protocol: tune on 2020–22 and 2023–25 (2023–25 weighs more); 2026 is the
holdout; 21-day indicator warm-up. Audit of February: 2026 was used in selection, its sensitivity
sweeps were degenerate, and its FOMC calendar was incomplete.

## February 2026 · GPT-5.2 + OpenClaw (archived)

`archive/2026-02/`: TRADING_INSIGHTS.md, the BEST_* strategy write-ups, 38 decision bundles and three
reference configs. Their numbers predate the cost, calendar and timing fixes, and the reference configs
use a format the code no longer reads.
