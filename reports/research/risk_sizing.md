# Does downsizing v1's riskiest trades beat downsizing at random?

20 December 2026 · XAUUSD · v1 (frozen stamp) · tuning periods only

## Rules fixed before any run

These rules were written before any sizing variant was run. Known beforehand, from the
[sizing diagnostic](er_sizing.md): across v1's 938 trades, ATR(20) and ER(40) at entry each rank with a trade's size
|r| and its adverse excursion (rank correlations of about 0.2, each beyond the other). Neither showed evidence of
predicting the mean return, and v1 holds 2 oz in 93–96% of its trades.

**Scope.** Frozen v1 (`trend_based_gates_v1.yaml`), 2020–22 and 2023–25. Only position size changes. Entries, exits,
gates, the time filter, costs (fee, spread, swap), the 1:20 margin check and the one-bar fill lag stay as configured.
Each variant runs through the existing strategy and engine: v1's own position series is rescaled, then passed to
`backtest_positions_account_margin`. No permanent gate, config change, CLI change or holdout.

**Trades.** A trade is a run of non-zero bars in v1's decided position, from its first bar in the period. Its entry
decision is the run's first bar. These are the same 938 trades as in the diagnostic. Every variant keeps each
trade's size from entry to exit.

### Variants

1. **v1:** its own `ema_strength_sizing`, 2 oz when the 15m EMA40–EMA300 gap is wide, otherwise 1 oz.
2. **Constant 2 oz** on every trade.
3. **ATR:** 2 oz, cut to 1 oz when ATR is elevated.
4. **ATR + ER:** 2 oz, cut to 1 oz when the combined score is elevated.
5. **Random:** for each informed variant (3, 4, and v1 itself), 10,000 trials, seed 42. Each trial cuts to 1 oz the
   same number of trades the variant cut, in each calendar year of entry, drawn at random from the trades the
   variant could have cut that year. The rest are 2 oz.

**Indicators at the entry decision**, on completed 15m bars given to the 5m bar the way the 15m gates do it:

- **ATR**, in dollars per oz: the 20-bar mean of the 15m true range, as `ema_sep` computes it. With fixed lots
  the account loses oz × the dollar move, so the dollar ATR per oz is the risk being sized. It is not divided by
  price.
- **ER(40)**, signed, as in the [ER check](er_check.md).

**When a trade counts as elevated.** Each trade is compared with v1's previous 100 entries in the same period,
which are all known by then. This is a causal trailing distribution, about eight months of trades. Entries
are used rather than all 15m bars because ER at entries sits far above its value over all bars.

- A trade's percentile for an indicator is the share of the window below it. ATR and ER count high as risky,
  following the diagnostic.
- **Variant 3** cuts a trade when its ATR percentile is above the window's own 2/3 quantile, which means the
  trade's ATR is in the window's top third.
- **Variant 4** gives each entry, and each trade in the window, a score: the mean of its ATR and ER percentiles
  within the window. It cuts the trade when its score is above the 2/3 quantile of the window's scores. That keeps
  the share cut near a third, as in variant 3, and weights ATR and ER equally, as the diagnostic found them about
  equally informative and nearly independent.
- A trade needs at least 20 earlier entries in its period. Before that it holds 2 oz, so the first 20 trades of
  each period can't be cut, by the rule or by its random control.

These thresholds and windows are set here once, and no other values are tried.

### Measures

Each measure is computed for each period, with $1,000 at the start:

- **Net return** in % and $; also each calendar year's P&L.
- **Maximum drawdown** on bar closes, as the explorer computes it.
- **Sharpe** on daily closes, as the explorer computes it (`metrics.sharpe`), for each period and each year.
- **Exposure:** the share of bars in the market (the same for every variant) and oz-time, the mean oz held per bar,
  as % of constant 2 oz.
- **Margin use:** the margin in use (oz × price ÷ 20) ÷ equity, its mean while in the market and its maximum, and
  the lowest margin level (equity ÷ margin; IC Markets calls at 100% and stops out at 50%). It is measured as the
  engine's `warn_on_low_margin` does: at each bar's close, for the position held during the bar, before that bar's
  fill. A trade's exit bar counts and the bar its entry fills on doesn't. (This timing was corrected after the
  first run, which measured after each bar's fill; no hypothesis or decision rule uses margin.)

Each informed variant's rank in its random control is the share of trials it beats on Sharpe, drawdown and net
return, given for each period separately along with the trials' 5th, 50th and 95th percentiles.

**How the random trials are computed.** With no blocked entry, everything the engine charges scales with oz:
price moves, fee, spread and swap. A trial's equity is therefore $1,000 plus the running sum, bar by bar, of each
trade's 1 oz P&L times its size. The script asserts this rebuilds the engine's equity for variants 1–4 and for the
first four trials of each random control in each period, run through the engine. It also asserts that no trial's equity falls below the margin a 2 oz entry
needs, so the margin check never blocks one.

### Hypotheses and what would disprove them

- **H1, ATR identifies risk worth cutting.** For the same number of cuts, variant 3 has a higher Sharpe and a
  shallower drawdown than random cuts.
  - It is *supported* if, in both periods, its Sharpe beats the random control's 95th percentile and its drawdown
    is shallower than the random median.
  - It is *contradicted* if its Sharpe falls below the random median in either period.
  - Anything in between is *not shown*. That is an absence of evidence, not evidence of absence.
- **H2, ER adds to ATR.** Variant 4 meets H1's test, and its Sharpe is higher than variant 3's in both periods. It
  is contradicted if its Sharpe is below variant 3's in both periods.
- **H3, cutting risky trades costs no more return than random cuts.** Each informed variant's net return is above
  its random control's 5th percentile in both periods. If it is below, the trades it cuts carried extra return as
  well as extra risk.

### Decisions

- **Adopt a risk-based sizing rule** (a permanent sizing gate, built and checked later with your go-ahead) only if
  the variant meets all of these:
  - H1's test is supported for it, in both periods.
  - Its Sharpe is at least v1's, and its drawdown is no deeper than v1's, in both periods.
  - Its yearly Sharpe beats its random control's median yearly Sharpe in at least 4 of the 6 years.
  - If both variants pass, ER goes in only if H2 holds; otherwise it is ATR alone.
  - Any adoption would still face mirrored gold and the shift ranks, and the holdouts only with your OK.
- **Otherwise** v1's sizing stays, and risk-normalized sizing is closed for now.
- **Descriptive, not for adoption:** v1's EMA sizing against constant 2 oz and against its own random control. This
  shows whether v1's existing downsizing does better than chance, and it could put the existing gate on the
  open-question list.

## Results

**Checks.** v1 was rebuilt through the rescaled position series exactly, to the cent and on every bar. For each of
the four variants and the 24 engine-run trials, the event-bar rebuild matches the engine's net, its drawdown and
its Sharpe from `metrics`. The executed sizes are the intended ones, and no trial's equity came near the margin a
2 oz entry needs. Each variant's lowest margin level, its bar and the equity there match the engine's own
`warn_on_low_margin`. The trades, ER and ATR are the diagnostic's. ATR cut 149 and 209 trades; ATR + ER cut 160 and
191, and 98 and 143 of those trades are the same ones.

### The variants

Each cell gives 2020–22 / 2023–25. Every variant is in the market for 22.3% and 26.4% of bars.

| Variant | Trades at 1 oz | Net | Max drawdown | Sharpe | oz-time (% of 2 oz) |
|---|---|---|---|---|---|
| v1 | 34 / 21 | $386 / $3,548 | −17.1% / −15.0% | 0.60 / 2.13 | 95.9 / 97.8 |
| Constant 2 oz | 0 / 0 | $404 / $3,538 | −15.6% / −14.7% | 0.61 / 2.10 | 100 / 100 |
| ATR | 149 / 209 | $341 / $2,648 | −13.7% / −13.4% | 0.60 / 2.09 | 83.2 / 76.1 |
| ATR + ER | 160 / 191 | $468 / $2,777 | −12.7% / −12.0% | 0.77 / 2.09 | 79.4 / 77.0 |

**Margin.** Every variant used at most 15.3% (2020–22) and 19.3% (2023–25) of equity as margin, a lowest margin
level of 655% and 519%, far from the 100% call. Mean use while in the market was 10.5–13.5%. Each variant's peak
came on a 2 oz trade, with equity (in brackets) at $1,000–1,300:

| Peak margin use | 2020–22 | 2023–25 |
|---|---|---|
| v1 | 15.22%, trade 1 ($998) | 19.25%, trade 21 ($1,009) |
| Constant 2 oz | 15.26%, trade 105 ($1,304) | 19.25%, trade 21 ($1,009) |
| ATR | 15.24%, trade 104 ($1,294) | 18.99%, trade 20 ($1,014) |
| ATR + ER | 15.22%, trade 1 ($998) | 18.99%, trade 20 ($1,014) |

**Dollar risk per oz.** The median ATR at entry was $2.55, $1.96, $2.22, $1.88, $2.64 and $4.53 per oz from 2020 to
2025, or 13.8, 11.0, 12.2, 9.7, 10.8 and 13.5 bp of price. Most of 2025's rise is gold's price. The trailing window
lagged behind it, so ATR cut 50% and 55% of the eligible trades in 2024 and 2025, against 26–39% before.

### Against random cuts of the same number

For each control the cells give the variant's value, then the trials' 5th / 50th / 95th percentiles, then the share
of trials the variant beats: lower Sharpe, deeper drawdown, less net. For oz-time the share is of trials holding
more exposure than the variant.

**2020–22**

| Control | Sharpe | Max drawdown (%) | Net ($) | oz-time (%) |
|---|---|---|---|---|
| ATR, 149 cuts | 0.60 (0.34 / 0.58 / 0.80) · 54% | −13.7 (−21.2 / −16.0 / −12.7) · 86% | 341 (167 / 343 / 513) · 49% | 83.2 (82.2 / 83.8 / 85.5) · 75% |
| ATR + ER, 160 | **0.77** (0.33 / 0.58 / 0.81) · **91%** | −12.7 (−21.4 / −15.9 / −12.6) · 95% | 468 (162 / 340 / 510) · 89% | 79.4 (81.0 / 82.7 / 84.4) · 99.9% |
| v1, 34 | 0.60 (0.48 / 0.61 / 0.71) · 43% | −17.1 (−19.3 / −16.1 / −14.4) · 25% | 386 (296 / 399 / 481) · 42% | 95.9 (95.3 / 96.3 / 97.2) · 76% |

**2023–25**

| Control | Sharpe | Max drawdown (%) | Net ($) | oz-time (%) |
|---|---|---|---|---|
| ATR, 209 cuts | 2.09 (1.81 / 1.98 / 2.14) · 85% | −13.4 (−17.0 / −14.2 / −12.2) · 72% | 2,648 (2,277 / 2,642 / 3,013) · 51% | 76.1 (75.9 / 77.6 / 79.4) · 92% |
| ATR + ER, 191 | **2.09** (1.83 / 2.00 / 2.16) · **81%** | −12.0 (−16.9 / −14.3 / −12.1) · 96% | 2,777 (2,385 / 2,746 / 3,112) · 56% | 77.0 (77.9 / 79.6 / 81.4) · 99.4% |
| v1, 21 | 2.13 (2.03 / 2.09 / 2.15) · 86% | −15.0 (−16.0 / −14.6 / −14.1) · 22% | 3,548 (3,326 / 3,482 / 3,593) · 82% | 97.8 (97.1 / 97.9 / 98.5) · 56% |

### By year

| Year | P&L: v1 / 2 oz / ATR / ATR + ER | Random median: ATR / ATR + ER | Sharpe: v1 / 2 oz / ATR / ATR + ER | Random trials below in Sharpe: ATR / ATR + ER |
|---|---|---|---|---|
| 2020 | 311 / 309 / 267 / 297 | 269 / 267 | 1.08 / 1.06 / 1.10 / 1.19 | 59% / 73% |
| 2021 | 19 / 46 / 31 / 87 | 37 / 36 | 0.15 / 0.27 / 0.21 / 0.47 | 45% / 85% |
| 2022 | 56 / 49 / 43 / 84 | 40 / 39 | 0.31 / 0.27 / 0.28 / 0.48 | 53% / 83% |
| 2023 | 441 / 437 / 390 / 431 | 380 / 368 | 1.51 / 1.48 / 1.49 / 1.61 | 65% / 89% |
| 2024 | 607 / 587 / 377 / 500 | 442 / 462 | 1.70 / 1.62 / 1.41 / 1.72 | 30% / 79% |
| 2025 | 2,501 / 2,514 / 1,881 / 1,846 | 1,822 / 1,918 | 3.11 / 3.14 / 3.30 / 2.88 | 97% / 34% |

A year's Sharpe uses that year's daily returns within the period's run.

### Against the rules

| Test | ATR | ATR + ER |
|---|---|---|
| H1: Sharpe above the random 95th percentile in both periods | no (54%, 85%) | no (91%, 81%) |
| H1: drawdown shallower than the random median in both | yes (86%, 72%) | yes (95%, 96%) |
| H1 verdict | not shown; not contradicted (above the median in both) | not shown; not contradicted |
| Sharpe ≥ v1's and drawdown no deeper, in both periods | no: Sharpe below v1's in both | no: Sharpe 2.09 against 2.13 in 2023–25 |
| Yearly Sharpe above the random median, ≥ 4 of 6 years | yes, 4 | yes, 5 |
| H2: ER adds to ATR | — | not shown (fails H1); its Sharpe is higher in both periods, by 0.0002 in 2023–25 |
| H3: net above the random 5th percentile in both | yes (49%, 51%) | yes (89%, 56%) |
| **Adopted** | **no** | **no** |

**After the results**, to read them (not part of the rules):

- **ATR + ER's random trials held more exposure than it did.** The trades it cut were held for 130 bars on average,
  against 99 for the eligible trades it kept, since high-ER trades last longer. So it cut more oz-time than 99.9%
  and 99.4% of random trials. Part of its drawdown edge over them is simply less exposure.
- **In 2025 random cuts of as many trades did no better than ATR.** They made a median $1,822 against ATR's $1,881,
  and its 2025 Sharpe beats 97% of trials. Its shortfall against constant 2 oz comes with the number of cuts: the
  rising dollar ATR made it cut half the year's trades.

## What this means

*Written after the results.*

1. **The evidence is insufficient that informed downsizing beats random downsizing.** Neither rule cleared the
   pre-set bar in either period. ATR's Sharpe sat at the random control's 54th and 85th percentiles, ATR + ER's at
   the 91st and 81st. Neither is contradicted, since both are above the median in both periods. The diagnostic's
   risk forecasts point the right way, but not clearly enough to show in a backtest of this size.
2. **There is no evidence that cutting the risky trades cost more return than random cuts** (H3). Net returns sit
   at the 49th–89th percentiles of random, above the 5th. That doesn't show the cost is the same: the test flags
   only an exceptionally poor return. In 2023–25 any net above $2,277 (ATR) or $2,385 (ATR + ER) would have passed,
   $370–390 below what the rules made. Both rules gave up $760–890 against constant 2 oz there, with 23–24% less
   oz-time.
3. **The drawdowns are the most favourable result, and the least certain.** Both rules have shallower drawdowns
   than most random cuts (ATR: 86% and 72% of trials; ATR + ER: 95% and 96%). But a maximum drawdown is one bad
   spell, and ATR + ER also held less exposure than almost every trial, because it cut longer trades.
4. **Dollar risk per oz rose with gold, and a dollar-ATR rule cut the best year hardest.** With fixed lots, the
   dollar risk of 1 oz rose 2.4× from 2023 to 2025. Equity grew about 4.5× over the period, so the risk per dollar of
   equity fell. A rule sized on dollar ATR cut half the trades in 2024–25, when the account could best afford them.
5. **Margin isn't what limits this account.** The most margin any variant used was 19.3% of equity (a level of
   519%), and downsizing lowered the peak by at most 0.3 points. Not every peak came on a trade no rule can cut.
   - In 2020–22 constant 2 oz peaked on trade 105, in early August 2020 with gold near $1,990. ATR cut that trade
     and peaked on trade 104, entered the same day, at 15.24% against 15.26%.
   - In 2023–25 v1 and constant 2 oz peaked on trade 21, the first a rule may cut. Both rules cut it and peaked on
     trade 20 instead, at 18.99% against 19.25%.
   - Only v1 and ATR + ER in 2020–22 peaked on trade 1, which no rule can cut.

   A cut peak gives way to a neighbouring 2 oz trade at much the same price and equity.
6. **v1's own EMA sizing shows no benefit either** (descriptive). Constant 2 oz had shallower drawdowns in both
   periods (−15.6% against −17.1%, and −14.7% against −15.0%) and a similar Sharpe (0.61 against 0.60, and 2.10
   against 2.13). Against random cuts of the same 34 and 21 trades, v1's drawdown is deeper than 75% and 78% of
   trials. With so few cuts that is no evidence it hurts, only none that it helps.

## Recommendation

**Don't implement risk-based sizing.** Nothing here meets the bar set beforehand, so v1's sizing stays and
risk-normalized sizing is closed for now. Trying a price-normalized ATR, another threshold or another window on
these years would be tuning. Reopen it only on independent data.

Whether `ema_strength_sizing` earns its place is a fair open question. Constant 2 oz did about as well in both
periods, with shallower drawdowns, but replacing the gate would change the strategy, so it needs its own decision.

## Limitations

- The random control matches the number of cuts in each year, not the exposure cut. For ATR + ER, which cut
  longer trades, it is not like for like.
- The trials keep the actual trade path, so dependence between trade outcomes is kept. They scatter the cuts
  across each year, while the rules cut in clusters during volatile spells, so the random spread may understate how
  far a clustered rule can land by chance. Percentiles near the 90s are less certain than they look.
- One threshold (top third), one window (100 entries) and one ATR definition (dollars per oz), set beforehand.
  Sizes are 1 or 2 oz only, and the first 20 trades of each period can't be cut.
- Maximum drawdown is one path statistic: a single bad spell decides it.
- The same tuning years as every earlier study.

## Reproduction

- **Inputs.** v1 stamp `src/quantlab/configs/research/trend_based_gates_v1.yaml`, at commit `0f85fb9`. The engine,
  strategy and pipeline were last changed at or before `414247d`; `metrics` in `0f85fb9`, which only added the
  feed comparison. Run details: config `fa59ab3aa307`, 5m and 15m data `70519237b93a` to 2025-12-31 22:00 UTC,
  calendar and rates `ab886828771b`. numba isn't installed in this venv, so the engine ran its Python loop. Both
  loops are kept and give the same result.
- **Run.** Use the script below with the repo's venv (`python risk_sizing.py`, about two minutes). `REPO` at its
  top is the repo's path, shown here as `<repo>`. It prints every table above, asserts the checks and rewrites four
  files in `raw/`:
  - `risk_sizing_trades.csv`: v1's 938 trades with the decision time, bars held, 1 oz net, ATR in $/oz and ÷ price,
    ER(40), the window percentile and score, eligibility, and each variant's size.
  - `risk_sizing_variants.csv`: each variant's net, drawdown, Sharpe, exposure, oz-time and margin use per period,
    with the trade, size and equity where margin use peaked.
  - `risk_sizing_random.csv`: each random control's 5th, 50th and 95th percentiles and the share of trials the
    variant beats, per period.
  - `risk_sizing_years.csv`: P&L and Sharpe per year for each variant, the random medians, and the share of trials
    below the variant's yearly Sharpe.

```python
"""Risk-based downsizing vs random downsizing on frozen v1. Tuning periods only (2020-22, 2023-25).

Variants: v1's own sizing, constant 2 oz, 1 oz when ATR(20) in $/oz is elevated, 1 oz when ATR and ER(40) together
are elevated, and for each informed variant 10,000 random trials that cut as many trades in each year.
Writes reports/research/raw/risk_sizing_*.csv and prints the tables in reports/research/risk_sizing.md.
Run with the repo's venv, from anywhere: python risk_sizing.py
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd

REPO = "<repo>"
os.chdir(REPO)
sys.path.insert(0, REPO + "/src")

from quantlab import rnd  # noqa: E402
from quantlab.engine import backtest as engine_bt, metrics  # noqa: E402
from quantlab.pipeline import backtest_config, decision_allow_mask, prepare_periods, run_config_periods  # noqa: E402
from quantlab.strategies.base import StrategyBase  # noqa: E402
from quantlab.strategies.trend_following import TrendStrategyWithGates  # noqa: E402

V1 = "src/quantlab/configs/research/trend_based_gates_v1.yaml"
OUT = "reports/research/raw/risk_sizing_"
ER_SIZING = "reports/research/raw/er_sizing_trades.csv"
WINDOW, MIN_PRIOR, TOP = 100, 20, 2 / 3  # previous entries compared with, entries needed first, cut above this quantile
TRIALS, SEED, ENGINE_TRIALS, CHUNK = 10_000, 42, 4, 100
INFORMED = ["v1", "atr", "atr_er"]  # variants with a random control
VARIANTS = ["v1", "const2", "atr", "atr_er"]


class Sized(StrategyBase):
    """A fixed decided-position series: v1's, with each trade's size replaced."""

    def __init__(self, decided: pd.Series):
        self.decided = decided

    @property
    def name(self) -> str:
        return "sized v1"

    def generate_positions(self, prices, *, context=None):
        return self.decided


def indicators(bars15: pd.DataFrame, index: pd.DatetimeIndex, atr_n: int) -> pd.DataFrame:
    """ER(40) and ATR(atr_n) in $/oz on completed 15m bars, given to 5m bars as the 15m gates do it."""
    c = bars15["close"].astype(float).dropna()
    c.index = pd.to_datetime(c.index)
    er = (c - c.shift(40)) / c.diff().abs().rolling(40, min_periods=40).sum()
    h, lo, pc = bars15["high"].reindex(c.index), bars15["low"].reindex(c.index), c.shift(1)
    tr = pd.concat([(h - lo).abs(), (h - pc).abs(), (lo - pc).abs()], axis=1).max(axis=1)
    atr = tr.rolling(atr_n, min_periods=atr_n).mean()
    return pd.DataFrame({"er40": er.reindex(index).ffill(), "atr_usd": atr.reindex(index).ffill(),
                         "close15": c.reindex(index).ffill()})


def window_cuts(atr: np.ndarray, er: np.ndarray, use_er: bool) -> tuple[np.ndarray, np.ndarray]:
    """Cut a trade when its score is above the 2/3 quantile of the previous WINDOW entries' scores.

    A score is the share of the window below the value (ATR, or the mean of the ATR and ER shares).
    """
    n = len(atr)
    cut, score = np.zeros(n, bool), np.full(n, np.nan)
    for k in range(MIN_PRIOR, n):
        w = slice(max(0, k - WINDOW), k)
        cols = [atr[w]] + ([er[w]] if use_er else [])
        now = [atr[k]] + ([er[k]] if use_er else [])
        s_w = np.mean([(v[None, :] < v[:, None]).mean(axis=1) for v in cols], axis=0)
        s_k = np.mean([(v < x).mean() for v, x in zip(cols, now)])
        score[k], cut[k] = s_k, s_k > np.quantile(s_w, TOP)
    return cut, score


def decided_with(base: pd.Series, run_id: np.ndarray, sizes: np.ndarray) -> pd.Series:
    """The decided positions with trade k (run_id k + 1) held at sizes[k] throughout."""
    full = np.r_[0.0, sizes]
    return pd.Series(full[run_id], index=base.index)


def engine_margin_warning(df: pd.DataFrame, price: np.ndarray, leverage: float) -> str:
    """warn_on_low_margin's own message for a run, with its threshold raised so that it always reports the lowest level."""
    saved, engine_bt.MARGIN_CALL_LEVEL = engine_bt.MARGIN_CALL_LEVEL, np.inf
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            engine_bt.warn_on_low_margin(df.index, price, df.equity.to_numpy(), df.contract_units.to_numpy(), leverage)
    finally:
        engine_bt.MARGIN_CALL_LEVEL = saved
    return str(w[0].message)


def simulate(pnl_e, trade_e, day_pos, day_year, year_pos, sizes, capital, n_years):
    """Equity on the event bars for each row of sizes (trials x trades): exact when no entry is blocked.

    Returns net $, max drawdown (fraction), Sharpe, lowest equity, yearly P&L and yearly Sharpe for each row.
    """
    s_full = np.c_[sizes, np.zeros(len(sizes))]  # column -1: bars outside any trade (pnl 0 there anyway)
    out = {k: [] for k in ["net", "mdd", "sharpe", "min_eq", "ypnl", "ysharpe"]}
    for a in range(0, len(sizes), CHUNK):
        eq = capital + np.cumsum(pnl_e[None, :] * s_full[a:a + CHUNK][:, trade_e], axis=1)
        eq0 = np.c_[np.full(len(eq), capital), eq]
        out["mdd"].append((eq0 / np.maximum.accumulate(eq0, axis=1) - 1).min(axis=1))
        out["net"].append(eq[:, -1] - capital)
        out["min_eq"].append(eq0.min(axis=1))
        closes = eq[:, day_pos]
        r = closes[:, 1:] / closes[:, :-1] - 1
        ry = day_year[1:]
        out["sharpe"].append(np.sqrt(252) * r.mean(axis=1) / r.std(axis=1, ddof=1))
        out["ysharpe"].append(np.stack([np.sqrt(252) * r[:, ry == y].mean(axis=1) / r[:, ry == y].std(axis=1, ddof=1)
                                        for y in range(n_years)], axis=1))
        ye = np.c_[np.full(len(eq), capital), eq[:, year_pos]]
        out["ypnl"].append(np.diff(ye, axis=1))
    return {k: np.concatenate(v) for k, v in out.items()}


def main() -> None:
    cfg = rnd._load_config(V1)
    bt = backtest_config(cfg)
    atr_n = {g["gate"]: g["params"] for g in cfg["pipeline"]}["ema_sep"]["atr_n"]
    periods = rnd._tuning_periods(cfg, with_holdout=[])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        prep = prepare_periods(cfg, periods)
        ref = run_config_periods(cfg, prepared=prep)
    print(f"{len(caught)} data warnings (gaps and holidays), as in every v1 run")
    print(rnd._details_line(rnd._run_details(cfg, [prep])))

    rng = np.random.default_rng(SEED)
    trade_rows, var_rows, year_rows, rand_rows = [], [], [], []
    for p in prep:
        load_start = p.load_start or p.start
        ef = pd.Timestamp(p.start, tz="UTC") if load_start < p.start else None
        mask = decision_allow_mask(pd.DatetimeIndex(p.prices.index), load_start, p.end, cfg=cfg, lag=bt.lag)
        decided = TrendStrategyWithGates.from_config(cfg, allow_mask=mask).generate_positions(
            p.prices, context={**p.context, "allow_mask": mask})
        px = p.prices[p.prices.index >= ef] if ef is not None else p.prices
        px = px.dropna().astype(float)
        px.index = pd.to_datetime(px.index)
        d = decided.reindex(px.index).fillna(0.0)
        nz = d.to_numpy() != 0
        start = nz & ~np.r_[False, nz[:-1]]
        run_id = np.cumsum(start) * nz  # 1..K inside decided runs, 0 outside
        k_n = int(start.sum())
        v1_size = d.to_numpy()[start]
        assert (pd.Series(d.to_numpy()[nz]).groupby(run_id[nz]).nunique() == 1).all(), "v1 changes size inside a trade"

        def engine(sizes: np.ndarray) -> pd.DataFrame:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                return Sized(decided_with(d, run_id, sizes)).run_backtest(p.prices, config=bt, evaluate_from=ef).df

        # The engine's trades for 1 oz each: P&L bars, held bars, and the per-oz P&L the trials rescale.
        one = engine(np.ones(k_n))
        u = one["contract_units"].to_numpy()
        h = np.r_[0.0, u[:-1]]
        tid = np.cumsum((h == 0) & (u != 0))
        inside = (u != 0) | (h != 0)
        trade_bar = np.where(inside, tid - 1, -1)
        assert tid[-1] == k_n and (np.flatnonzero((h == 0) & (u != 0)) == np.flatnonzero(start) + 1).all()
        pnl1 = one["pnl"].to_numpy()
        assert np.abs(pnl1[~inside]).max() == 0.0
        held = np.bincount(tid[u != 0] - 1, minlength=k_n)

        sized_v1 = engine(v1_size)
        assert np.allclose(sized_v1.equity.to_numpy(), ref[p.name].equity.to_numpy(), atol=1e-9, rtol=0), "v1 not rebuilt"

        # Indicators at each entry decision and the informed variants' cuts.
        full = pd.DatetimeIndex(pd.to_datetime(p.prices.index))  # with the warm-up, so the first bars have values
        ind = indicators(p.context["bars_15m"], full, atr_n).reindex(px.index).to_numpy()[start]
        er, atr_usd, close15 = ind[:, 0], ind[:, 1], ind[:, 2]
        assert np.isfinite(ind).all()
        cut_atr, pct_atr = window_cuts(atr_usd, er, use_er=False)
        cut_ae, score_ae = window_cuts(atr_usd, er, use_er=True)
        dec_ts = px.index[start]
        year = dec_ts.year.to_numpy()
        eligible_w = np.arange(k_n) >= MIN_PRIOR
        sizes = {"v1": v1_size, "const2": np.full(k_n, 2.0),
                 "atr": np.where(cut_atr, 1.0, 2.0), "atr_er": np.where(cut_ae, 1.0, 2.0)}
        eligible = {"v1": np.ones(k_n, bool), "atr": eligible_w, "atr_er": eligible_w}

        # Event bars: P&L bars, day closes and year ends (equity is flat everywhere else).
        idx = pd.DatetimeIndex(px.index)
        day = idx.normalize()
        day_end = np.r_[day[1:] != day[:-1], True]
        year_end = np.r_[idx.year[1:] != idx.year[:-1], True]
        ev = inside | day_end | year_end
        e_of_bar = np.cumsum(ev) - 1
        pnl_e, trade_e = pnl1[ev], trade_bar[ev]
        years = sorted(set(idx.year))
        day_pos = e_of_bar[day_end]
        day_year = np.searchsorted(years, idx.year[day_end])
        year_pos = e_of_bar[year_end]
        cap = bt.initial_capital
        sim = lambda s: simulate(pnl_e, trade_e, day_pos, day_year, year_pos, s, cap, len(years))  # noqa: E731
        need_margin = 2 * float(px.max()) / bt.leverage  # the most a 2 oz entry needs in this period
        oz_time = lambda s: (s * held).sum(axis=-1) / (2 * held.sum())  # noqa: E731

        print(f"\n{p.name}: {k_n} trades, v1 rebuilt to the cent; trades cut: "
              + ", ".join(f"{v} {int((sizes[v] == 1).sum())}" for v in ["v1", "atr", "atr_er"])
              + f"; ATR and ATR+ER cut the same trade {int((cut_atr & cut_ae).sum())} times")

        # The deterministic variants through the engine, checked against the event-bar rebuild.
        res = {}
        for v in VARIANTS:
            df = sized_v1 if v == "v1" else engine(sizes[v])
            s = sim(sizes[v][None, :])
            eq = df.equity
            assert abs(s["net"][0] - (eq.iloc[-1] - cap)) < 1e-6
            assert abs(100 * s["mdd"][0] - metrics.max_drawdown_percent(eq)) < 1e-9
            assert abs(s["sharpe"][0] - metrics.sharpe(eq)) < 1e-9
            assert (np.abs(df.contract_units.to_numpy()) == np.r_[0.0, sizes[v]][np.where(u != 0, tid, 0)]).all()
            # Margin as warn_on_low_margin measures it: the position open during each bar (held from the bar
            # before), at the bar's close, so before an exit at that bar fills and after an entry's first bar.
            held_v = np.r_[0.0, df.contract_units.to_numpy()[:-1]]
            on = held_v != 0
            util = np.abs(held_v[on]) * px.to_numpy()[on] / bt.leverage / eq.to_numpy()[on]
            peak = np.flatnonzero(on)[np.argmax(util)]
            msg = engine_margin_warning(df, px.to_numpy(), bt.leverage)
            assert (f"lowest {1 / util.max():.0%} at {px.index[peak].isoformat(sep=' ', timespec='minutes')} "
                    f"(equity ${eq.iloc[peak]:,.2f}") in msg, "margin use differs from the engine's"
            res[v] = s
            var_rows.append({
                "period": p.name, "variant": v, "trades_1oz": int((sizes[v] == 1).sum()), "net_usd": s["net"][0],
                "net_pct": 100 * s["net"][0] / cap, "max_dd_pct": 100 * s["mdd"][0], "sharpe": s["sharpe"][0],
                "in_market_pct": metrics.exposure_from_position(df), "oz_time_pct": 100 * oz_time(sizes[v]),
                "margin_use_mean_pct": 100 * util.mean(), "margin_use_max_pct": 100 * util.max(),
                "margin_level_min_pct": 100 / util.max(), "margin_peak_trade": int(trade_bar[peak]) + 1,
                "margin_peak_oz": abs(held_v[peak]), "margin_peak_equity": eq.iloc[peak], "lowest_equity": s["min_eq"][0]})
            for j, y in enumerate(years):
                year_rows.append({"period": p.name, "year": y, "variant": v, "pnl_usd": s["ypnl"][0, j],
                                  "sharpe": s["ysharpe"][0, j]})

        # Random controls: as many 1 oz trades in each year as the variant, drawn from the trades it could cut.
        for v in INFORMED:
            mat = np.full((TRIALS, k_n), 2.0)
            for y in years:
                pool = np.flatnonzero(eligible[v] & (year == y))
                n_cut = int(((sizes[v] == 1) & (year == y)).sum())
                if n_cut:
                    pick = np.argsort(rng.random((TRIALS, len(pool))), axis=1)[:, :n_cut]
                    mat[np.arange(TRIALS)[:, None], pool[pick]] = 1.0
            assert ((mat == 1).sum(axis=1) == (sizes[v] == 1).sum()).all()
            r = sim(mat)
            assert r["min_eq"].min() > need_margin, "a trial could have had an entry blocked by margin"
            for i in range(ENGINE_TRIALS):  # a few trials through the engine itself
                eq = engine(mat[i]).equity
                assert abs(r["net"][i] - (eq.iloc[-1] - cap)) < 1e-6 and abs(r["sharpe"][i] - metrics.sharpe(eq)) < 1e-9
            ot = oz_time(mat)
            me = res[v]
            row = {"period": p.name, "variant": v, "trials": TRIALS, "trades_1oz": int((sizes[v] == 1).sum())}
            for m, val, trials in [("sharpe", me["sharpe"][0], r["sharpe"]), ("max_dd_pct", 100 * me["mdd"][0], 100 * r["mdd"]),
                                   ("net_usd", me["net"][0], r["net"]), ("oz_time_pct", 100 * oz_time(sizes[v]), 100 * ot)]:
                row[f"{m}_variant"] = val
                for q in (5, 50, 95):
                    row[f"{m}_p{q}"] = np.percentile(trials, q)
                row[f"{m}_share_below"] = (trials < val).mean()  # for drawdown: the share of trials with a deeper one
            rand_rows.append(row)
            for j, y in enumerate(years):
                year_rows.append({"period": p.name, "year": y, "variant": f"random_{v}",
                                  "pnl_usd": np.median(r["ypnl"][:, j]), "sharpe": np.median(r["ysharpe"][:, j]),
                                  "variant_sharpe_share_above": (r["ysharpe"][:, j] < me["ysharpe"][0, j]).mean()})

        trade_rows.append(pd.DataFrame({
            "period": p.name, "trade": np.arange(1, k_n + 1), "decision_ts": dec_ts, "year": year, "held_bars": held,
            "pnl_1oz": np.bincount(trade_bar[inside], weights=pnl1[inside], minlength=k_n), "close15": close15,
            "atr_usd": atr_usd, "atr_pct_price": atr_usd / close15, "er40": er, "atr_share_below": pct_atr,
            "atr_er_score": score_ae, "eligible": eligible_w, "oz_v1": v1_size, "oz_atr": sizes["atr"],
            "oz_atr_er": sizes["atr_er"]}))

    trades = pd.concat(trade_rows, ignore_index=True)
    if os.path.exists(ER_SIZING):  # the same trades and ER as the diagnostic
        old = pd.read_csv(ER_SIZING)
        assert len(old) == len(trades) and np.allclose(old.er40.to_numpy(), trades.er40.to_numpy(), rtol=1e-5)
        assert np.allclose(old.atr20n.to_numpy(), trades.atr_pct_price.to_numpy(), rtol=1e-5)
        print("\nThe trades, ER(40) and ATR(20) ÷ price match the sizing diagnostic's")
    var, yr, rand = pd.DataFrame(var_rows), pd.DataFrame(year_rows), pd.DataFrame(rand_rows)
    pd.set_option("display.width", 250)
    print("\n## Variants")
    print(var.round(3).to_string(index=False))
    print("\n## Random controls (variant's value, trial percentiles, share of trials below the variant)")
    for m in ["sharpe", "max_dd_pct", "net_usd", "oz_time_pct"]:
        print(rand[["period", "variant"] + [c for c in rand.columns if c.startswith(m + "_")]].round(3).to_string(index=False))
    print("\n## By year")
    print(yr.pivot_table(index=["period", "year"], columns="variant", values="pnl_usd", sort=False).round(0).to_string())
    print(yr.pivot_table(index=["period", "year"], columns="variant", values="sharpe", sort=False).round(2).to_string())
    print(yr.dropna(subset=["variant_sharpe_share_above"]).pivot_table(
        index=["period", "year"], columns="variant", values="variant_sharpe_share_above", sort=False).round(3).to_string())
    print("\n## ATR in $/oz at entry, by year (median, and 2 oz x ATR as % of $1,000)")
    print(trades.groupby("year").atr_usd.median().to_frame("median").assign(
        two_oz_pct=lambda f: 100 * 2 * f["median"] / 1000).round(2).to_string())

    trades.to_csv(OUT + "trades.csv", index=False, float_format="%.6g")
    var.to_csv(OUT + "variants.csv", index=False, float_format="%.6g")
    yr.to_csv(OUT + "years.csv", index=False, float_format="%.6g")
    rand.to_csv(OUT + "random.csv", index=False, float_format="%.6g")


if __name__ == "__main__":
    main()
```
