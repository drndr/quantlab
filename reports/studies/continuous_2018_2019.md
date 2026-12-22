# One account through 2018 and 2019

21 December 2026 · XAUUSD · Frozen v6 and v4 · Requested holdout diagnostic

**V6 ended at $801.05 and reached a 28.10% intrabar drawdown.** Both versions exceeded the 20% drawdown limit
while maintaining ample modeled margin. The account was still below its January 2018 high at the end of 2019.
Keep the strategies frozen. This run fails the drawdown test for deploying 2 oz on $1,000.

The question was whether carrying the account through two losing years would breach 20% drawdown or the
modeled 50% stop-out level. Staying inside both limits would have cleared this historical risk check.
Both years had already been examined separately. This tests the path of the account and supplies no new
independent evidence for choosing a strategy.

![Daily account equity and intrabar drawdown across 2018 and 2019](continuous_2018_2019.png)

## Continuous results

Each strategy starts with $1,000, warms up once and carries its equity, positions, indicators and running
peaks across January 2019. Each ends flat. Buy and hold is the unlevered, cost-free reference and ended
at $1,164.41 (+16.44%, maximum close drawdown 14.93%). Its exposure differs from both strategies.

| Two-year result | v6 | v4 |
|---|---:|---:|
| Final equity | $801.05 | $818.68 |
| Net return | −19.90% | −18.13% |
| NY daily Sharpe (95% interval) | −0.70 [−2.15, 0.49] | −0.65 [−2.08, 0.50] |
| Entries / time long | 411 / 21.1% | 311 / 21.3% |
| Gross trading P&L | −$34.44 | −$46.81 |
| Commission / spread / swap | $57.54 / $65.76 / $41.21 | $43.54 / $49.76 / $41.21 |
| Net P&L | −$198.95 | −$181.32 |
| Maximum close drawdown | 28.02% ($292.75) | 27.04% ($285.42) |
| Maximum intrabar drawdown | 28.10% ($293.79) | 27.15% ($286.81) |
| Lowest intrabar equity | $751.77 | $769.66 |
| Minimum intrabar margin level | 506.6% | 518.3% |
| First drawdown over 20%, intrabar | 3 Oct 2019 | 4 Oct 2019 |
| Drawdown at final close from highest close | 23.33% | 22.45% |

**The effect of the January reset.** A separate v6 account starting 2019 at $1,000 lost $52.91 and
drew down 21.12% at closes. The continuous account began 2019 at $853.96. Its positions and dollar P&L
matched the fresh account on every 2019 bar. Measuring against just the peaks reached in 2019 gives
24.22% drawdown on that smaller balance. Retaining the 2018 peak raises this to **28.02%**.
V4 also matched its fresh run bar for bar in 2019.

**Recovery.** V6 peaked at a close of $1,044.79 on 25 January 2018. It first crossed 20% intrabar
in the bar ending 17:30 UTC on 3 October 2019 and at a close at 19:55 UTC that day. It bottomed at
a close of $752.04 on 23 December. Of that $292.75 decline, $140.74 was gross trading loss and $152.01
was costs including swap. The last eight days recovered $49.01. The peak remained unrecovered after
705 full days. The last close at or above the starting $1,000 was 16 April 2018.

## Where the losses came from

USD. Costs include commission and spread on each fill plus overnight swap. The drawdown column measures
the deepest drop during each quarter from the highest close so far, including previous quarters.

| Quarter | v6 entries | Gross | Costs | Net | End equity | Close DD | v4 net |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2018 Q1 | 57 | +30.40 | 21.26 | +9.14 | 1,009.14 | 7.74% | +25.79 |
| 2018 Q2 | 36 | −68.46 | 13.26 | −81.73 | 927.41 | 11.27% | −81.16 |
| 2018 Q3 | 43 | −38.76 | 16.97 | −55.73 | 871.67 | 16.65% | −49.60 |
| 2018 Q4 | 72 | +9.40 | 27.11 | −17.72 | 853.96 | 18.33% | −30.01 |
| 2019 Q1 | 53 | +80.71 | 22.52 | +58.20 | 912.16 | 19.39% | +62.26 |
| 2019 Q2 | 35 | −6.71 | 14.27 | −20.98 | 891.17 | 18.04% | −15.48 |
| 2019 Q3 | 49 | −10.86 | 23.13 | −34.00 | 857.18 | 18.20% | −35.82 |
| 2019 Q4 | 66 | −30.16 | 25.97 | −56.13 | 801.05 | 28.02% | −57.30 |

- **2018** lost $146.04 (14.60%). Q2 and Q3 together lost $137.46 net. The full year lost $67.43
  before $78.62 of costs.
- **2019** lost $52.91 (6.20% of the carried balance). Gold rose $234.92/oz. V6 earned $32.99 gross
  and paid $85.90. June, blocked by both strategies, accounted for $86.88/oz of the rise. This is a market
  move, not the profit the strategy would have earned. V6 lost $158.08 net from September through November.
- **AM auction avoidance** improved gross P&L by $12.37, but 100 additional round trips cost $30
  ($14 commission plus $16 spread). Swap was unchanged. V6 finished $17.64 behind v4. Removing this
  difference would still leave a drawdown above 27%. Figures are rounded separately.

## Measurement and reproduction

[Monthly data](raw/continuous_2018_2019.csv) · [Study script](continuous_2018_2019.py) · [Earlier standalone runs](holdout_2018.md)

Run from the repo root in the project environment, with local 5m and 15m Dukascopy XAUUSD data from
11 December 2017 through 31 December 2019. This explicitly runs the 2018–19 holdout and a 2019 reset control.
Engine, calendar, rates and frozen stamps at `bcb71ee`. The optional figure uses matplotlib.

```sh
python reports/studies/continuous_2018_2019.py --plot
```

- The strategy fills at the next 5m close after each decision. Both use a 21-day warm-up, fixed 2 oz,
  1:20 leverage and stamp costs. The study reconstructs equity from held units, price changes, turnover,
  fees and swap on every bar. Sharpe uses NY 17:00 days, annualized at 252, with 2,000 circular bootstrap
  draws of 21-day blocks (seed 42). Quarters and months use UTC close timestamps.
- For intrabar drawdown, mark the previous close's position at the bar high and low, charge rollover
  at the start of its booking bar and execution costs at the close. Compare each low with prior highs
  and each close with all highs through that bar. Allowing the current high to precede its low gave
  the same worst drawdown for both accounts. The CSV and chart use that high-before-low ordering.
- Margin uses the engine's conservative reference, the higher of the previous and current closes.
  Neither account triggered the 100% warning or the 50% stop-out diagnostic. There is no forced
  liquidation or additional slippage model. OHLC cannot establish actual broker fills.
- 141,702 five-minute evaluation bars. Missing weekdays were 30 March 2018 and 19 April 2019.
  Neither strategy held a position across any of the 11 flagged within-session gaps. Missing bars
  can still affect signals. Blank monthly margin values mean there was no exposure.
