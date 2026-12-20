# How much of v1's profit is exposure, and how much is timing?

17 December 2026 · XAUUSD · [v1](../../src/quantlab/configs/research/trend_based_gates_v1.yaml)

**Timing made up about two thirds of v1's gross profit over 2020–25: 68.6% measured against its average position in
each period, 65.1% against its average in each year. The rest is what holding that average all the time would have
earned. This describes what happened. It does not show that v1 can predict.**

## The split

Every price change is multiplied by the ounces held into it, flat time included. The average position is taken
out, and what is left is timing:

```
gross  =  average oz × total price change  +  sum of (oz held − average oz) × price change
net    =  gross − commission − spread − swap
```

All amounts are USD. Each period starts at $1,000.

| | | Avg oz | Exposure | Timing | Gross | Commission | Spread | Swap | Net |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **2020–22** | **v1** | 0.43 | 129.88 | 432.68 | 562.56 | 62.09 | 70.96 | 43.70 | 385.81 |
|   | Gated 1 oz | 0.22 | 67.70 | 226.48 | 294.18 | 32.23 | 36.84 | 22.94 | 202.16 |
|   | MA crossover | 0.52 | 156.96 | −46.00 | 110.96 | 82.57 | 94.36 | 48.64 | −114.61 |
|   | Passive | 0.43 | 129.88 | 0.00 | 129.88 | 0.00 | 0.00 | 41.49 | 88.39 |
| **2023–25** | **v1** | 0.52 | 1,287.39 | 2,667.68 | 3,955.06 | 65.31 | 74.64 | 267.32 | 3,547.80 |
|   | Gated 1 oz | 0.26 | 658.22 | 1,318.30 | 1,976.52 | 33.39 | 38.16 | 135.93 | 1,769.04 |
|   | MA crossover | 0.55 | 1,375.56 | 658.17 | 2,033.73 | 77.91 | 89.04 | 236.81 | 1,629.98 |
|   | Passive | 0.52 | 1,287.39 | 0.00 | 1,287.39 | 0.00 | 0.00 | 235.24 | 1,052.15 |

- **Gated 1 oz:** v1 with its size capped at 1 oz.
- **MA crossover:** v1's signal (EMA 30/110) at 1 oz without any gates, so it also trades in June and around FOMC.
- **Passive:** a constant holding of v1's average ounces. It earns exactly v1's exposure part.

## What explains the gap between the periods?

| v1 | 2020–22 | 2023–25 | Change |
|---|---:|---:|---:|
| Exposure | $130 | $1,287 | +$1,158 |
| Timing | $433 | $2,668 | +$2,235 |
| Commission, spread and swap | −$177 | −$407 | −$231 |
| **Net** | **$386** | **$3,548** | **+$3,162** |

- **Exposure grew because gold did.** v1's average holding rose by a fifth. Gold's price change was eight times larger
  ($303 and $2,491 per oz).
- **Timing grew about sixfold.** Gold's average price was about 45% higher, so price level alone looks too small to explain
  it. How much it contributed needs a separate experiment: the higher level is itself partly the result of the rise.
- **The ungated signal improved too.** At 1 oz its timing rose by $704, against $1,092 with the gates. The same rule did
  better in later years, which points to friendlier trends. The split alone can't prove that.

## What do size and the gates add?

- **The gates improved timing in all six years.** At 1 oz, timing is higher with them than without by $24 (2022) to $306
  (2023) a year, and by $272 and $660 over the two periods. They also cut time in the market by more than half.
- **In 2023–25 they did not raise gross profit.** It was $57 lower than the crossover's. Their $139 net advantage
  came from $196 less in costs. In 2020–22 they added $183 gross and saved $134 in costs.
- **Sizing mostly multiplies.** Its own timing contribution is small and inconsistent. Against gated 1 oz scaled up to
  v1's average ounces, v1's timing is $2 lower in 2020–22 and $89 higher in 2023–25. By year the difference runs
  from −$25 (2021) to +$43 (2024).

## Year by year

| | | Avg oz | Exposure | Timing | Gross | Commission | Spread | Swap | Net |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **2020** | **v1** | 0.48 | 179.59 | 193.11 | 372.70 | 22.61 | 25.84 | 13.57 | 310.67 |
|   | Gated 1 oz | 0.25 | 92.87 | 93.80 | 186.67 | 11.66 | 13.32 | 7.01 | 154.69 |
|   | MA crossover | 0.55 | 209.06 | −26.26 | 182.80 | 28.67 | 32.76 | 14.02 | 107.36 |
|   | Passive | 0.48 | 179.59 | 0.00 | 179.59 | 0.00 | 0.00 | 12.21 | 167.38 |
| **2021** | **v1** | 0.42 | −29.16 | 101.62 | 72.46 | 20.09 | 22.96 | 10.47 | 18.94 |
|   | Gated 1 oz | 0.22 | −15.43 | 66.75 | 51.32 | 10.57 | 12.08 | 5.62 | 23.05 |
|   | MA crossover | 0.51 | −35.28 | −67.30 | −102.58 | 27.02 | 30.88 | 11.15 | −171.63 |
|   | Passive | 0.42 | −29.16 | 0.00 | −29.16 | 0.00 | 0.00 | 9.10 | −38.26 |
| **2022** | **v1** | 0.39 | −2.18 | 119.59 | 117.40 | 19.39 | 22.16 | 19.65 | 56.20 |
|   | Gated 1 oz | 0.20 | −1.13 | 57.32 | 56.19 | 10.01 | 11.44 | 10.32 | 24.42 |
|   | MA crossover | 0.49 | −2.76 | 33.49 | 30.73 | 26.88 | 30.72 | 23.47 | −50.33 |
|   | Passive | 0.39 | −2.18 | 0.00 | −2.18 | 0.00 | 0.00 | 19.20 | −21.38 |
| **2023** | **v1** | 0.44 | 103.09 | 444.98 | 548.07 | 20.23 | 23.12 | 64.05 | 440.67 |
|   | Gated 1 oz | 0.22 | 52.13 | 220.29 | 272.42 | 10.22 | 11.68 | 32.19 | 218.33 |
|   | MA crossover | 0.51 | 121.10 | −85.88 | 35.22 | 26.18 | 29.92 | 51.09 | −71.97 |
|   | Passive | 0.44 | 103.09 | 0.00 | 103.09 | 0.00 | 0.00 | 52.48 | 50.61 |
| **2024** | **v1** | 0.49 | 276.78 | 458.40 | 735.18 | 22.54 | 25.76 | 80.27 | 606.61 |
|   | Gated 1 oz | 0.26 | 144.13 | 216.12 | 360.25 | 11.72 | 13.40 | 41.42 | 293.70 |
|   | MA crossover | 0.56 | 314.59 | 88.04 | 402.62 | 26.56 | 30.36 | 77.22 | 268.48 |
|   | Passive | 0.49 | 276.78 | 0.00 | 276.78 | 0.00 | 0.00 | 74.46 | 202.31 |
| **2025** | **v1** | 0.62 | 1,048.67 | 1,623.14 | 2,671.81 | 22.54 | 25.76 | 123.00 | 2,500.51 |
|   | Gated 1 oz | 0.31 | 532.42 | 811.43 | 1,343.85 | 11.45 | 13.08 | 62.31 | 1,257.01 |
|   | MA crossover | 0.58 | 984.83 | 611.06 | 1,595.89 | 25.17 | 28.76 | 108.50 | 1,433.46 |
|   | Passive | 0.62 | 1,048.67 | 0.00 | 1,048.67 | 0.00 | 0.00 | 114.13 | 934.54 |

Gold's yearly price change per oz: 2020 +$378, 2021 −$69, 2022 −$6, 2023 +$235, 2024 +$562, 2025 +$1,695.

v1's timing is positive in all six years. The crossover's is negative in 2020, 2021 and 2023.
In 2021 and 2022, when gold fell slightly, v1's timing was $102 and $120, but its net profit was
only $19 and $56.

For v1, gated 1 oz and the crossover, the years' gross, costs and net add up to the period's. Exposure and timing do
not, because each year has its own average. Holding more in stronger years counts as timing over a whole period: $18 in
2020–22 and $141 in 2023–25 for v1. That is why the annual averages give the lower timing share.

The passive rows do not add up. Each one is a separate holding, resized to v1's average ounces in its own window.

## Why this is not evidence of predictive ability

- **It uses hindsight.** The average position and the total price change are only known at the end of each window.
- **The gates were chosen on these years.** The ungated signal has no consistent timing. The consistent part comes from
  the gates, which February tuned for profit on the same data. Six better years out of six are therefore not
  six independent confirmations.
- **One year dominates.** 2025 supplied $1,623 of the $2,668 timing in 2023–25.
- **There is no error bar.** The split can't say how often luck would do as well. v1's Sharpe interval for 2020–22
  (−0.41 to 1.48) includes zero.
- **The exposure part is not neutral either.** v1 is long-only by design, in years when gold rose. The passive
  holding needs a size known only afterwards, and fractions of an ounce the account can't trade.

Evidence would need a test that v1 could fail, such as sliding its positions along the price history or running it
on mirrored prices. Both are deferred. Until then, timing is a description of where the profit was booked.

## Method and reproduction

- Positions are the engine's executed ounces, after the one-bar delay. The average is over 5-minute price changes,
  so a weekend counts once, like any other bar.
- A price change belongs to the year in which it ends. Holdouts were not run.
- The passive holding is already in place at the window's first close. It pays swap but no commission or spread
  (buying it would cost 3 to 5 cents).
- The command stops if exposure plus timing differs from the engine's gross P&L, or if costs do not reconcile with
  the change in equity. A separate bar-by-bar calculation gave the same figures.
- Prices `70519237b93a`, calendar and rates `ab886828771b`. The loader flagged nine missing weekdays and seven
  intraday gaps, which may include market closures.

```
quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v1.yaml --format text
```
