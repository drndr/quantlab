# Journal

Research log, newest entry first. Unless stated otherwise, numbers come from
`quantlab-rnd run --config src/quantlab/configs/trend_based/current.yaml` on the tuning periods
(2020–22 and 2023–25), each starting from $1,000; "total" is the sum of the two period returns.
Max drawdown is in brackets.

## Current results

`current.yaml`, the same as the stamp `configs/research/trend_based_gates_v1.yaml` (2026-12-15):

| Period | Return | Max drawdown | Sharpe |
|---|---|---|---|
| 2020–22 | +38.58% | −17.13% | 0.60 |
| 2023–25 | +354.78% | −14.97% | 2.13 |
| **Total** | **393.36%** | | |

Baselines on the same periods: buy & hold 156.08%, MA crossover 151.54%, mean reversion −36.21%
(see 2026-12-15).

## Current holdouts

Not used for tuning; last run 2026-12-15 at the user's request (the explorer shows them in every report).

| Holdout | Return | Max drawdown | Sharpe |
|---|---|---|---|
| 2019 | −6.46% | −22.23% | −0.34 |
| 2026 (to 13 Dec) | +153.49% | −18.27% | 1.72 |

## Configuration

`current.yaml` (= `trend_based_gates_v1`), gates in pipeline order ([GATES.md](GATES.md)):

| Gate | Parameters |
|---|---|
| base signal | EMA 30 / 110 |
| `ema_sep` | 15m EMA 50 / 300, ATR 20, sep_k 0.07 |
| `nochop` | 15m EMA 20, ≥ 25 of 40 closes above it |
| `time_filter` | FOMC: flat 2h before to 0.5h after; June blocked |
| `ema_strength_sizing` | 15m EMA 40 / 300, ATR 20, strong_k 0.2 → size 1 or 2 |
| `shock_exit` | exit on a 5m bar move ≥ 0.7% |

Costs: $7 per lot round turn, spread $0.08/oz, swap fed funds + 1.10%. Warm-up 21 days.

---

## 2026-12-15 · Cost stress of trend_based_gates_v1

Does v1 survive worse execution than the $0.08 average spread? Code `a276ce9`, tuning periods, data
fingerprint `70519237b93a`. Extra slippage is per side, on top of the config's costs.

| Variant | 2020–22 | 2023–25 | Total |
|---|---|---|---|
| v1 as configured | +38.58% (−17.13%) | +354.78% (−14.97%) | 393.36% |
| Slippage +$0.04/oz | +31.49% (−19.64%) | +347.32% (−15.86%) | 378.80% |
| Slippage +$0.10/oz | +20.84% (−23.53%) | +336.12% (−17.20%) | 356.96% |
| Slippage +$0.20/oz | +3.10% (−30.31%) | +317.46% (−19.48%) | 320.56% |
| Slippage +$0.30/oz | −14.64% (−40.53%) | +298.80% (−21.81%) | 284.16% |
| Slippage +$0.50/oz | −50.12% (−63.74%) | +261.48% (−26.63%) | 211.36% |
| Swap fed funds + 2% (config: 1.10%) | +36.20% (−17.99%) | +350.58% (−15.29%) | 386.78% |
| Swap fed funds + 3% | +33.55% (−18.96%) | +345.91% (−15.64%) | 379.46% |
| Fills one bar later | +51.81% (−15.33%) | +366.30% (−14.65%) | 418.12% |
| Fills two bars later | +42.08% (−15.40%) | +370.86% (−15.00%) | 412.94% |
| Together: +$0.10, swap + 2%, one bar later | +31.68% (−17.57%) | +343.44% (−16.56%) | 375.12% |
| *MA crossover, the same together* | *−28.33% (−58.15%)* | *+142.72% (−41.00%)* | *114.38%* |

- **2023–25 is robust:** it would take about $1.90/oz of extra slippage per side to lose the profit.
- **2020–22 is thin:** break-even is about $0.22/oz per side, and the drawdown passes the 20% cap from
  roughly $0.05. At +$0.10 the return (+20.84%) is no better than buy & hold's (+19.91%).
- **Slippage matters, swap and speed don't:** 1–2% more swap costs 7–14 points. Later fills don't hurt, so
  the edge doesn't depend on fast execution. They even help, but that is no reason to add a delay:
  it would be one more choice made on the same years.
- Open: what slippage the account really gets; the config assumes none beyond half the spread.
- Decision: none; v1 unchanged.
- Rerun the slippage rows: `quantlab-rnd sweep --sweep <file>` with
  `base: src/quantlab/configs/research/trend_based_gates_v1.yaml` and
  `grid: {costs.spread_per_lot: [4, 8, 14, 24, 34, 54]}` ($0.10/oz per side = 10). For swap, the grid key is
  `costs.swap.long_over_fed_funds`; later fills are `lag=2` / `lag=3` in the engine's `BacktestConfig`.

## 2026-12-15 · Fixes from an external review · `a276ce9`

Claims checked on the tuning periods before fixing. **v1 is unchanged: 393.36%** (+38.58% / +354.78%),
same config and data fingerprints.

- **Holdouts leaked into the trades report:** its month and duration tables pooled holdout trades with
  tuning trades. They now use scored trades only; a holdout has only its own row and drilldown. All
  explorer reports were regenerated.
- **Trade ledger:** `side` said "flat" for every trade (the lookup dropped the timezone); now long for
  all 461 / 477. `costs_total` now includes the overnight swap ($43.70 / $267.32 for v1).
- **Unscheduled events** (2019-10-11 and the three 2020 emergency actions; new `scheduled` column in
  `events.csv`) have no "before" window, and only decisions made after the release react to them. No
  effect in 2020–22: removing the three events altogether changes no position.
- **Blocked entries:** when the margin check blocks an entry, the engine's `position` and `lots` are now 0,
  so it no longer counts as a trade or as exposure. v1 has none on the tuning periods. Golden: only
  `margin_check`'s position changed (181 bars, 2 → 0); its equity is the same.
- **Time filter:** the bar size was read as if timestamps were always in nanoseconds. With microseconds
  (the default in newer pandas; our data files are in nanoseconds) the last decisions before a window
  were allowed.
- **Run details** add `calendar_rates_sha256`: the calendar and fed funds rows up to the last bar. It is
  separate, so the data fingerprints recorded so far stay valid. Now `ab886828771b`.
- **Sweeps:** opening a holdout no longer lets a candidate that moves the periods score its dates.
- **Explorer:** a failed trade breakdown is reported, and the previous one is deleted.
- Wording: buy & hold has no costs and is bought one bar after the first close, like every trade; the
  mean reversion line in the entry below said it lost in both periods.
- Not changed: the time filter takes market hours from the bars' own times, so an unexpected data
  outage could affect the decision before it. On the tuning periods this matters for 6 decisions, all
  next to ordinary weekends, which are known in advance.
- **Holdouts rerun (user asked): unchanged**, 2019 −6.46% (−22.23%), 2026 +153.49% (−18.27%). The
  unscheduled event of 11 October 2019 changes no position.
- Seen in the new reports: the mean reversion baseline runs out of margin in 2026. From 23 March its
  account can't cover 1 oz, so it has 229 trades; blocked entries used to be counted as trades.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v1.yaml`
  (holdouts: add `--with-holdout 2019 2026`).

Still open: the config's `roots` is ignored; missing data days pass silently; Sharpe is annualised with
252 days; unused exit gates and `corr` use the previous bar. Next research: cost stress, the `ema_sep`
and `nochop` parameter neighbourhood, constant 2 oz.

## 2026-12-15 · Three baselines through the pipeline; current.yaml stamped as trend_based_gates_v1 · `e94aafd`

- **Stamp:** `configs/research/trend_based_gates_v1.yaml` is `current.yaml` at `6696c6a`, with its
  results in a header comment. Stamps are never edited (a change is v2);
  `tests/test_research_configs.py` pins each file's hash. Same config fingerprint as `current.yaml`
  (`fa59ab3aa307`), same results: 393.36%.
- **Baselines** ([baselines.py](src/quantlab/baselines.py)) now run through `pipeline.py` with the
  config's periods, 21-day warm-up and costs, in the explorer and with `quantlab-rnd run --baseline NAME`.
  Before, the explorer ran them on its own: no warm-up and hard-coded settings.
  - MA crossover is now EMA 30/110, the strategy's own signal without its gates (was SMA 20/100).
    It equals the ablation's "base signal only" row exactly.
  - Mean reversion: same rule and positions; its loop runs on numpy (0.2 s instead of 3.5 s for three
    years of 5m bars).
  - Buy & hold: unchanged (gold's price from each period's first close, no costs).
- **Explorer:** buy & hold, MA crossover, mean reversion, then each research config, then Current.
  Reports go to `reports/baselines/`, `reports/research/` and `reports/trend_based/current*.html`.

Tuning periods (data fingerprint `e4c4f319e765`: XAUUSD 5m only, which is all the baselines read):

| Baseline | 2020–22 | 2023–25 | Total | Sharpe 2020–22 / 2023–25 |
|---|---|---|---|---|
| Buy & hold | +19.91% (−22.01%) | +136.17% (−12.17%) | 156.08% | 0.41 / 1.67 |
| MA crossover | −11.46% (−46.36%) | +163.00% (−37.43%) | 151.54% | −0.08 / 1.27 |
| Mean reversion | −38.63% (−53.63%) | +2.42% (−38.92%) | −36.21% | −0.60 / 0.17 |
| *trend_based_gates_v1* | *+38.58% (−17.13%)* | *+354.78% (−14.97%)* | *393.36%* | *0.60 / 2.13* |

- The gates turn the MA crossover's −46% drawdown into −17% and more than double the return; v1 beats
  buy & hold in both periods, on Sharpe as well (buy & hold is unlevered, v1 holds 1–2 oz).
- Mean reversion on 5m loses in 2020–22 and about breaks even in 2023–25 (+2.42%), after costs.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/trend_based/current.yaml --baseline NAME`
  (`buy_and_hold`, `ma_crossover`, `mean_reversion`).
- v1 is the fixed reference for later changes, such as the open ablation questions (constant 2 oz,
  FOMC windows, `shock_exit`).

## 2026-12-14 · Gate ablation: each gate of current.yaml left out in turn

Code `bab2232`, data fingerprint `70519237b93a`. Each row is `current.yaml` with one change, run like
`quantlab-rnd run`; "Δ" is the change in total against the baseline.

| Variant | 2020–22 | 2023–25 | Total | Δ | Trades |
|---|---|---|---|---|---|
| Baseline | +38.58% (−17.13%) | +354.78% (−14.97%) | 393.36% | | 461 / 477 |
| − `ema_sep` | +19.62% (−20.63%) | +324.38% (−20.47%) | 344.00% | −49.36 | 674 / 684 |
| − `nochop` | +35.76% (−29.64%) | +338.00% (−19.66%) | 373.75% | −19.61 | 658 / 669 |
| − `time_filter` | +28.03% (−19.84%) | +331.44% (−24.56%) | 359.47% | −33.89 | 492 / 510 |
| − FOMC windows only | +39.38% (−17.69%) | +351.24% (−15.81%) | 390.62% | −2.74 | 460 / 473 |
| − June block only | +27.24% (−19.28%) | +336.56% (−23.73%) | 363.80% | −29.56 | 493 / 514 |
| − `ema_strength_sizing` (size 1) | +20.22% (−9.61%) | +176.90% (−9.14%) | 197.12% | −196.24 | 461 / 477 |
| − `shock_exit` | +47.74% (−16.49%) | +345.04% (−17.11%) | 392.78% | −0.58 | 461 / 477 |
| Base signal only (size 1) | −11.46% (−46.36%) | +163.00% (−37.43%) | 151.54% | −241.82 | 1180 / 1113 |
| Sizing gate → always 2 oz | +40.43% (−15.64%) | +353.81% (−14.68%) | 394.24% | +0.88 | 461 / 477 |

- **Earn their place:** `ema_sep`, `nochop` and the June block. Without any one of them the worst
  drawdown breaks the 20% cap; their main job is cutting drawdown (at size 1, the filters take the
  base signal from −46% to −10%).
- **`ema_strength_sizing` is leverage, not selection:** with `ema_sep` on, almost every trade is
  already "strong" (average size 1.92 / 1.96). Always 2 oz gives the same result (394.24%, drawdown
  −15.64%); Sharpe is unchanged at size 1 (2.13 in 2023–25).
- **About zero:** FOMC windows (−2.7) and `shock_exit` (−0.6). Both move results between periods
  rather than adding: without `shock_exit`, 2020–22 is better (+47.74%) and 2023–25 worse with a
  deeper drawdown.
- **June block:** June loses in 5 of 6 years without it (2020 −$56, 2021 −$22, 2022 −$36,
  2023 −$112, 2024 −$69, 2025 +$3). But June was picked as the worst month from these same years,
  so some of that consistency is selection. The holdouts' Junes (2019, 2026) are the real test.
- Decision: none yet.

## 2026-12-14 · No-lookahead test for every gate; sweep samples replay from their JSON · `bab2232`

- **Truncation test** ([tests/test_gate_truncation.py](tests/test_gate_truncation.py)): each gate's
  positions on data cut off at bar T must equal the full-data positions up to T. Cuts at every bar
  where the positions change, plus every 17 bars; five days of synthetic data with a weekend. One
  case per registered gate (a new gate fails the test until it has one), plus the gates combined in
  the canonical order. A check on real data confirms 5m and 15m bars are both stamped at their close,
  which the 15m gates rely on.
- Result: every current gate passes. Ten kinds of planted lookahead (next-bar shift, centred window,
  backward fill, whole-segment max; in 9 gates and the base signal) are all caught. A peek that keeps a
  trade alive (whole-segment max) shows only between position changes, hence the regular cuts.
- Not covered: the time filter's allow mask is taken as known in advance (calendar), so the
  unscheduled-event lookahead from the open list is not tested here.
- **Sweep samples** used the sweep file's key order, but the JSON output sorts keys, so a sample
  replayed from its output could draw other candidates (found by an external review). Keys are now
  sorted for sampling and for candidates.
- `./check.sh` unit tests: about 1 minute (the truncation test is about 50 s of it).

## 2026-12-14 · quantlab-rnd: each sweep candidate gets its own data; holdouts protected by date · `a0a2206`

Fixes from the reviews' open list. Results unchanged: `run` gives the same numbers as before (393.36%).

- **Sweeps** loaded data once, for the base config, so a candidate that changed the warm-up, periods
  or symbols still ran on the base data. Now each candidate gets the data its own config reads (shared
  when equal). Check: sweeping `periods.warmup_days: [0, 21]` gives 392.12% and 393.36% (before, both
  candidates ran on the 21-day data).
- **Holdouts** are protected by date as well as name: a scored period may not overlap a holdout's
  dates, and a sweep candidate may not unhide, rename or move one.
- One ranking (within the drawdown cap, smallest overshoot, total return, then average Sharpe);
  the second, unused "best" tracking is gone.
- Random sweeps (`kind: sample`) take a `seed` (default 0), recorded in the output; unknown keys in
  a sweep file raise.
- JSON output is strict (NaN → null) and has a `run` block: commit (and whether `src/` or `data/`
  differ from it), config fingerprint, data fingerprint, last bar.
- Rerun the check: a sweep file with `base: src/quantlab/configs/trend_based/current.yaml` and
  `grid: {periods.warmup_days: [0, 21]}`, then `quantlab-rnd sweep --sweep <file>`.

Still open: unscheduled events get a "before" window (lookahead); reports use requested, not executed,
positions; the config's `roots` is ignored; missing data days pass silently; Sharpe is annualised
with 252 days (~310 daily values a year); unused exit gates and `corr` use the previous bar.

## 2026-12-14 · Time-filter boundaries: weekends, data end, month edges · `13d1d0e`

A second review found that the timing fix counted "two bars ahead" in rows: across a weekend the next
row is two days later, so the strategy bought 2 oz at Friday 30 June 2023's last bar and carried it
over the weekend into July (−$3.45). A backtest ending inside June could also enter on its last bar.
Now a decision is allowed only if no blocked time falls in the interval it would hold, in clock time;
after the data ends, a blocked window is assumed to continue. Month blocks now follow each bar's time
span (the bar stamped 1 July 00:00 is June's last five minutes).

| | Before | After |
|---|---|---|
| 2020–22 | +38.28% (−17.18%) | +38.58% (−17.13%) |
| 2023–25 | +354.43% (−15.23%) | +354.78% (−14.97%) |
| Total | 392.71% | 393.36% |

- Check: no held interval touches blocked clock time in either period.
- Golden: only `time_filter_months` changed, on two bars (the month edge and the data end).
- Holdouts rerun (user asked): unchanged, 2019 −6.46%, 2026 +153.49%. Neither has the boundary
  case (30 June 2019 was a Sunday; 30 June 2026 a Tuesday).

## 2026-12-14 · Docs: README, GATES, JOURNAL, AGENTS; February research archived · `46bcc82`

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

Still open from the review:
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
First opening (user asked): −1.34% (−20.51%) while gold rose 18.4%.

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
+387.37% vs +387.33%). Forward test of February's frozen config on 2026 (26 Feb–20 Nov): +56.2%,
while gold fell 31.5%. Protocol: tune on 2020–22 and 2023–25 (2023–25 weighs more); 2026 is the
holdout; 21-day indicator warm-up. Audit of February: 2026 was used in selection, its sensitivity
sweeps were degenerate, and its FOMC calendar was incomplete.

## February 2026 · GPT-5.2 + OpenClaw (archived)

`archive/2026-02/`: TRADING_INSIGHTS.md, the BEST_* strategy write-ups, 38 decision bundles and three
reference configs. Their numbers predate the cost, calendar and timing fixes, and the reference configs
use a format the code no longer reads. 1 Jan–25 Feb 2026 was used in February's selection.
