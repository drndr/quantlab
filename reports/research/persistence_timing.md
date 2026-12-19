# Does gold's recent trend persistence predict v1's next month?

19 December 2026 · XAUUSD · v1 (frozen stamp) · tuning periods only

**Not supported, so no persistence gate. v1 does earn when gold trends: in 2023–25 the 10 months in which gold's
daily moves persisted made $2,440 of its $3,548, and a month's persistence ranks with v1's result that month at
+0.57. But it can't be seen in advance. Persistence over the past six months ranks with v1's next month at +0.13
in 2020–22 and +0.17 in 2023–25, which is not significant once the periods' different levels are set aside
(p = 0.24), and 3- and 12-month windows scatter around zero. Gold's trendiness doesn't carry from one month to the
next, so v1 is a bet on gold's regime that this can't time.**

## Rules fixed before any run

**Question.** v1 seems to make money when gold's moves persist over days and lose it when they reverse: across
2019–26, its weak years had 3-day variance ratios of 0.87–0.92 and its two best years 1.14–1.15 (each about ±0.14).
Can that be seen in advance? Does gold's trend persistence over the past six months predict v1's result in the next
month?

**Hypothesis.** Yes: months that follow persistent stretches are better for v1. It is not supported if the rank
correlation is not positive in both tuning periods, or not significant pooled. With about 30 months a period, the
test can only detect a fairly strong link (pooled rank correlation above about 0.2); a weak one would go unseen.

**Decision this can change.** Whether a persistence gate is worth building and testing. If the link isn't there, v1
is a bet on gold's regime that can't be timed this way, and gate work on these years stops.

**Data.** Tuning years only: 15m XAUUSD closes from 2020-01-01 to 2025-12-31, and v1's monthly P&L from its two
tuning-period backtests. No 2019 or 2026 data. A prediction is made only when its whole trailing window lies inside
2020–25, so with six months the first is for July 2020.

**Measures.**
- *Outcome:* v1's net P&L in a month divided by gold's price at the start of the month, so the higher prices of later
  years don't dominate. June is left out: v1 is flat in June.
- *Primary predictor:* the overlapping variance ratio of 15m log returns at 288 bars (about three trading days), over
  the six months up to the last close before the month. Above 1 means moves persisted, below 1 that they reversed.
- *Secondary, reported but not deciding:*
  1. v1's own normalized P&L over the past six months: does the strategy's recent record predict its next month?
  2. The same month's variance ratio at 96 bars (about a day), against the same month's outcome: a check of the
     mechanism, not a timing signal.
  3. The primary with 3- and 12-month windows, for sensitivity.
- *Statistic:* Spearman rank correlation, in each period and pooled, with a one-sided permutation p-value (10,000
  permutations, seed 42). The pooled test permutes within each period, so a difference in level between the
  periods doesn't count as timing. Also the mean outcome in months after a variance ratio above 1 against months after one at
  or below 1. The threshold is fixed at 1, not fitted.

**Rule.** Supported if the primary's rank correlation is positive in both periods, its pooled one-sided p is below
0.05, and months after a ratio above 1 beat months after one at or below 1 in both periods. Otherwise not supported.

## Results

Rank correlation of each measure with v1's normalized result, and its one-sided p-value. Junes are left out.

| Measure | 2020–22 | 2023–25 | Pooled |
|---|---|---|---|
| **Primary:** 3-day ratio, past 6 months | +0.130 (p 0.25, n 28) | +0.167 (p 0.18, n 33) | +0.193 (p 0.24, n 61) |
| v1's own past 6 months | −0.295 (p 0.93, n 28) | +0.017 (p 0.46, n 33) | +0.114 (p 0.74, n 61) |
| Same month, 1-day ratio (mechanism) | +0.123 (p 0.25, n 33) | **+0.568 (p 0.0005, n 33)** | **+0.385 (p 0.001, n 66)** |
| 3-day ratio, past 3 months | +0.143 (p 0.23, n 30) | −0.146 (p 0.79, n 33) | +0.004 (p 0.56, n 63) |
| 3-day ratio, past 12 months | +0.008 (p 0.48, n 22) | +0.086 (p 0.31, n 33) | +0.152 (p 0.33, n 55) |

The pooled primary, +0.193, is higher than either period's because both the ratio and v1's results are higher in
2023–25 (median ratio 1.05 against 0.95). Permuting within each period discounts that, which is why its p-value is
0.24, not the 0.07 a plain test of 61 months would give.

| v1's result by the past six months' 3-day ratio | 2020–22 | 2023–25 |
|---|---|---|
| Months after a ratio above 1 | 10, +$83 | 19, +$2,653 |
| Months after a ratio at or below 1 | 18, −$36 | 14, +$895 |
| Mean normalized result, above 1 / at or below 1 (× 1,000) | +4.49 / −1.42 | +47.65 / +24.36 |

The rule's three conditions:

| Condition | Result |
|---|---|
| Primary positive in both periods | yes, +0.13 and +0.17 |
| Pooled one-sided p below 0.05 | **no, 0.24** |
| Months after a ratio above 1 better in both periods | yes |

**Not supported.** The direction is right, but the link is too weak to separate from chance, and it doesn't hold
across window lengths: with three months it reverses in 2023–25, and with twelve it is near zero in both periods.
v1's own record doesn't predict its next month either; in 2020–22, good stretches tended to be followed by worse
months (−0.30).

## Why it can't be timed

*Added after the results.* The mechanism holds, at least in 2023–25. The 10 months in which gold's daily moves
persisted (1-day ratio above 1) made $2,440 of v1's $3,548; the other 23 made $1,107. In 2020–22 the split was
even: 11 months made $201 and 22 made $185. But persistence itself doesn't persist. The past six months' 3-day
ratio ranks with the next month's 1-day ratio at −0.36 in 2020–22 and +0.06 in 2023–25, and one month's 1-day
ratio with the next month's at −0.21 and +0.14. Gold's trending months come without warning, so a filter based on
the recent past can't pick them.

A gate that sat out each month after a ratio at or below 1 would have avoided a $36 loss in 2020–22 and given up
$895, a quarter of the profit, in 2023–25. This is a description, not a tested gate.

## What this means

- **v1 is a bet on gold's regime.** It earns when gold trends over days, and in 2023–25 69% of its profit came in
  under a third of the months. Nothing in the recent past, neither gold's persistence nor v1's own results, says which
  months those will be. Taking v1 means holding it through the months that don't pay, as in 2021–22, which made $75
  between them.
- **The decision: no persistence gate.** A gate built on trailing persistence would have cost money in the period
  that weighs more. Together with the search, this closes gate work on these years: the gates can't be retuned into
  a better result, and the one mechanism they share can't be timed.
- **It fits the earlier results.** Every retune failed because each period rewards the settings that match its own
  persistence, and persistence changes without warning.

## Limitations

- **Power.** About 30 months a period. A weak link, a rank correlation around 0.15, could exist and go unseen. But
  the windows disagree, and even the primary's split would have cost money as a gate.
- **Monthly resolution.** A gate acts bar by bar. Persistence over hours might behave differently, but the
  month-to-month result gives no reason to expect it.
- **Noisy measure.** A 1-day ratio from one month of 15m bars is uncertain by about ±0.25, and a 3-day ratio over
  six months by about ±0.18. That weakens every correlation here, including the mechanism's.
- **Normalization.** Dividing by gold's price keeps 2025 from dominating; the rank tests are unaffected within a
  period.

## Reproduction

Run on `1e2bc75`; the strategy, engine and pipeline last changed in `414247d`. v1's backtests use data `70519237b93a`
and reproduce its period returns ($385.81 and $3,547.80). The ratios read the 15m closes in
`data/dukascopy_15m_ohlc/XAUUSD/2020` to `2025` directly. Monthly table: [`raw/persistence_timing_months.csv`](raw/persistence_timing_months.csv),
one row per month: v1's P&L in USD, gold's price at the month's start, the normalized result, and each ratio.

The study uses a temporary script, not the CLI. Replace `<repo>` with the repository's path and run
`python persist.py`.

<details>
<summary>persist.py</summary>

```python
"""Does gold's trailing trend persistence predict v1's next month? Tuning years only (2020-25).

Writes persist_months.csv (one row per month) and prints the tests fixed in
reports/research/persistence_timing.md. Run from anywhere: python persist.py
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

REPO = "<repo>"
SCRATCH = os.path.dirname(os.path.abspath(__file__))
os.chdir(REPO)
sys.path.insert(0, REPO + "/src")

from quantlab import rnd  # noqa: E402
from quantlab.pipeline import prepare_periods, run_config_periods  # noqa: E402

START, END = pd.Timestamp("2020-01-01", tz="UTC"), pd.Timestamp("2026-01-01", tz="UTC")


def closes_15m() -> pd.Series:
    files = [f for y in range(2020, 2026) for f in sorted(glob.glob(f"data/dukascopy_15m_ohlc/XAUUSD/{y}/*.parquet"))]
    d = pd.concat([pd.read_parquet(f, columns=["ts", "close"]) for f in files])
    s = d.drop_duplicates("ts").set_index("ts")["close"].sort_index()
    return s[(s.index >= START) & (s.index < END)]


def variance_ratio(close: pd.Series, q: int) -> float:
    """Lo-MacKinlay overlapping variance ratio of log returns at q bars."""
    r = np.diff(np.log(close.to_numpy()))
    T = len(r)
    mu = r.mean()
    s_a = ((r - mu) ** 2).sum() / (T - 1)
    cs = np.concatenate([[0.0], np.cumsum(r)])
    sums = cs[q:] - cs[:-q]
    m = q * (T - q + 1) * (1 - q / T)
    return float(((sums - q * mu) ** 2).sum() / m / s_a)


def v1_monthly() -> pd.Series:
    cfg = rnd._load_config("src/quantlab/configs/research/trend_based_gates_v1.yaml")
    periods = rnd._tuning_periods(cfg, with_holdout=[])
    runs = run_config_periods(cfg, prepared=prepare_periods(cfg, periods))
    out = []
    for name, bt in runs.items():
        eq = bt["equity"]
        me = eq.resample("ME").last()
        pnl = me.diff()
        pnl.iloc[0] = me.iloc[0] - 1000.0
        out.append(pnl)
    s = pd.concat(out).sort_index()
    s.index = s.index.to_period("M")
    return s


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    rx, ry = pd.Series(x).rank().to_numpy(), pd.Series(y).rank().to_numpy()
    return float(np.corrcoef(rx, ry)[0, 1])


def perm_p(df: pd.DataFrame, col: str, n: int = 10_000, seed: int = 42) -> float:
    """One-sided p of Spearman(col, outcome) >= observed, permuting outcomes within each period."""
    rng = np.random.default_rng(seed)
    # Permuting the outcomes permutes their ranks, so rank once and permute the ranks.
    rx, ry = df[col].rank().to_numpy(), df["outcome"].rank().to_numpy()
    g = df["period"].to_numpy()
    obs = float(np.corrcoef(rx, ry)[0, 1])
    idx = [np.flatnonzero(g == k) for k in np.unique(g)]
    hits = 0
    for _ in range(n):
        yp = ry.copy()
        for i in idx:
            yp[i] = ry[rng.permutation(i)]
        hits += np.corrcoef(rx, yp)[0, 1] >= obs - 1e-12
    return (hits + 1) / (n + 1)


def main() -> None:
    c = closes_15m()
    pnl = v1_monthly()
    months = pd.period_range("2020-01", "2025-12", freq="M")
    rows = []
    for m in months:
        t0 = m.start_time.tz_localize("UTC")
        t1 = (m + 1).start_time.tz_localize("UTC")
        price0 = c[c.index < t0].iloc[-1] if (c.index < t0).any() else c[c.index >= t0].iloc[0]
        row = {"month": str(m), "period": "2020-2022" if m.year <= 2022 else "2023-2025",
               "pnl_usd": float(pnl.get(m, np.nan)), "price0": float(price0)}
        row["outcome"] = row["pnl_usd"] / row["price0"]
        for w in (3, 6, 12):  # trailing window, whole months before m, inside 2020-25 only
            w0 = (m - w).start_time.tz_localize("UTC")
            row[f"vr3d_{w}m"] = variance_ratio(c[(c.index >= w0) & (c.index < t0)], 288) if w0 >= START else np.nan
        row["vr1d_same"] = variance_ratio(c[(c.index >= t0) & (c.index < t1)], 96)
        rows.append(row)
    df = pd.DataFrame(rows)
    df["own_6m"] = [df["outcome"].iloc[i - 6:i].sum() if i >= 6 else np.nan for i in range(len(df))]
    df.to_csv(os.path.join(SCRATCH, "persist_months.csv"), index=False)

    use = df[~df["month"].str.endswith("-06")]  # v1 is flat in June
    print(f"v1 monthly P&L check: total {df['pnl_usd'].sum():.2f} USD (2020-22 {df[df.period == '2020-2022'].pnl_usd.sum():.2f},"
          f" 2023-25 {df[df.period == '2023-2025'].pnl_usd.sum():.2f})")
    tests = [("vr3d_6m", "primary: 3-day VR, past 6 months"), ("own_6m", "v1's own past 6 months"),
             ("vr1d_same", "same-month 1-day VR (mechanism)"), ("vr3d_3m", "3-day VR, past 3 months"),
             ("vr3d_12m", "3-day VR, past 12 months")]
    for col, label in tests:
        d = use.dropna(subset=[col, "outcome"])
        print(f"\n== {label} [{col}]")
        for p in ("2020-2022", "2023-2025"):
            dp = d[d.period == p]
            print(f"  {p}: n={len(dp):2d}  rho={spearman(dp[col].to_numpy(), dp['outcome'].to_numpy()):+.3f}"
                  f"  p={perm_p(dp, col):.4f}   median {dp[col].median():.3f}")
        print(f"  pooled:    n={len(d):2d}  rho={spearman(d[col].to_numpy(), d['outcome'].to_numpy()):+.3f}  p={perm_p(d, col):.4f}")
        if col.startswith("vr"):
            for p in ("2020-2022", "2023-2025"):
                dp = d[d.period == p]
                hi, lo = dp[dp[col] > 1], dp[dp[col] <= 1]
                print(f"  {p}: after VR>1 n={len(hi):2d} mean {1e3 * hi.outcome.mean():+.2f}  "
                      f"| VR<=1 n={len(lo):2d} mean {1e3 * lo.outcome.mean():+.2f}   (outcome x1000)")


if __name__ == "__main__":
    main()
```

</details>
