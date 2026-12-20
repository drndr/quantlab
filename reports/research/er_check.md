# Does Kaufman's Efficiency Ratio add anything to v1's filters?

20 December 2026 · XAUUSD · v1 (frozen stamp) · tuning periods only

## Rules fixed before any run

Written before any Efficiency Ratio was computed. What I had already seen: v1's trades and their net (the session
attribution study, `session_attribution_trades.csv`), the gates' formulas, and the ideas note that proposes ER(10)
with ADX on 15m bars. No ER value, on any data.

**Scope.** A check, not a gate: frozen v1 (`trend_based_gates_v1.yaml`), 2020–22 and 2023–25, v1's usual 21-day
indicator warm-up. No gate code, no tuning, no holdout, no change to code or configs.

**Measures.** All three are computed on finished 15m bars and given to each 5m bar the way the 15m gates do it (the
last 15m bar closed at or before the 5m bar's close).

- **ER(n)**, signed because v1 is long only: (Cₜ − Cₜ₋ₙ) ÷ Σ|Cᵢ − Cᵢ₋₁| over the last n 15m closes. It is +1 for a
  straight rise, −1 for a straight fall and near 0 for noise (about ±1/√n for a random walk). **Primary n = 40**, the
  same 10 hours of 15m bars that `nochop` counts over. n = 10 (the ideas note's), 20 and 80 are reported but decide
  nothing.
- **`ema_sep`'s margin:** (EMA 50 − EMA 300) ÷ ATR 20 on 15m bars. The gate passes above 0.07.
- **`nochop`'s count:** how many of the last 40 15m closes are above their EMA 20. The gate passes at 25 or more.

The script checks that the two recomputed measures reproduce the gates' own pass/fail on every bar.

**Step 1: is ER a copy of a gate?** Over the 5m bars where v1's EMA 30/110 crossover is long (the bars the filters
choose from), the Spearman rank correlation of ER(40) with each gate's measure, per period. A gate counts as copied
if the correlation is at least 0.7 in both periods.

**Step 2: does ER at entry predict v1's trades?** Over v1's own trades (461 and 477), ER(40) at the entry decision,
which is the 5m bar before the entry fill (the engine fills a decision at the next bar's close). The outcome is the
trade's net P&L ÷ (oz × the entry fill's price), so 1 and 2 oz trades and 2020 and 2025 prices compare. Spearman
correlation per period, with a one-sided p from 10,000 permutations within the period (seed 42). Pooled: the same
correlation on ranks taken within each period, with permutations within periods. The script also checks that both
gates pass at every entry decision.

**Hypothesis.** ER measures how efficiently price moved, which `ema_sep` (net trend ÷ volatility) and `nochop`
(persistence above a short EMA) measure only partly. If so, ER is not a copy of either gate, and among trades that
already passed both gates, a higher ER at entry goes with a better trade.

**Decision.** What the result can change is whether an ER gate gets built (gate code, golden and truncation cases,
then the shift-rank and mirrored-gold tests, holdouts only with the user's OK).

- **ER copies both gates:** a single ER gate replacing `ema_sep` and `nochop` (7 parameters for 2) becomes a
  candidate experiment, at the pass rate the two gates have now, so nothing is tuned.
- **ER copies one gate:** no ER gate. Replacing that gate would save at most one parameter.
- **ER copies neither:** an added ER gate becomes a candidate only if step 2 passes: correlation above 0 in both
  periods and pooled p below 0.05. Otherwise no ER gate.

Net by ER tercile at entry is reported for reading, not deciding: a threshold picked from it would be tuned on
these years.

## Results

**Checks.** The recomputed measures give both gates' own pass/fail on every 5m bar. v1's trades are rebuilt from
its backtest and sum to its net to the cent ($385.81 and $3,547.80). Both gates pass, and the crossover is long, at
every one of the 938 entry decisions.

### Step 1: ER is not a copy of either gate

Spearman correlation over the 5m bars where the crossover is long (110,268 in 2020–22, 117,454 in 2023–25):

| ER lookback (15m bars) | With `ema_sep`'s margin, 2020–22 / 2023–25 | With `nochop`'s count, 2020–22 / 2023–25 |
|---|---|---|
| 10 | −0.10 / −0.06 | −0.15 / −0.12 |
| 20 | −0.11 / −0.06 | −0.04 / −0.01 |
| **40 (primary)** | **0.11 / 0.14** | **0.61 / 0.62** |
| 80 | 0.52 / 0.53 | 0.54 / 0.54 |

ER(40) shares about 0.6 with `nochop`'s count, which counts over the same 10 hours, and little with `ema_sep`'s
margin. Both are under 0.7, so by the rule ER copies neither gate and step 2 decides. The shorter ERs, including
the ideas note's ER(10), are close to unrelated to both gates. At v1's entry decisions, after the gates have
selected, ER(40)'s correlations fall to −0.18 / −0.17 with the margin and 0.11 / 0.05 with the count.

### Step 2: ER at entry does not predict v1's trades

Spearman correlation of ER at the entry decision with the trade's net return, one-sided p from 10,000 permutations:

| ER lookback | 2020–22 (461 trades) | 2023–25 (477 trades) | Pooled |
|---|---|---|---|
| 10 | −0.10 (p 0.99) | +0.04 (p 0.20) | −0.03 (p 0.82) |
| 20 | −0.08 (p 0.96) | −0.03 (p 0.74) | −0.05 (p 0.95) |
| **40 (primary)** | **−0.06 (p 0.91)** | **−0.05 (p 0.86)** | **−0.06 (p 0.95)** |
| 80 | −0.08 (p 0.96) | +0.10 (p 0.01) | +0.01 (p 0.35) |

ER(40) ranks slightly against the trade in both periods and in every year (2020 −0.05, 2021 −0.09, 2022 −0.06,
2023 −0.11, 2024 −0.04, 2025 −0.02). **Step 2 fails.** The one positive, low-p cell, ER(80) in 2023–25, is one
of eight descriptive cells; it is negative in 2020–22 and pooled p is 0.35.

**Trades by ER(40) tercile at entry**, for reading, not deciding (returns in basis points of the gold notional):

| Period | Tercile | ER(40) up to | Net | Mean | Median | Win rate | Mean win / mean loss |
|---|---|---|---|---|---|---|---|
| 2020–22 | low | 0.13 | −108 | −1.8 | −10.3 | 32% | 37.6 / −20.8 |
| | mid | 0.23 | 128 | 3.0 | −13.2 | 33% | 58.2 / −23.8 |
| | high | 0.61 | 366 | 7.2 | −11.2 | 40% | 67.5 / −33.5 |
| 2023–25 | low | 0.12 | 1,037 | 10.3 | −6.8 | 36% | 63.3 / −20.1 |
| | mid | 0.22 | 1,257 | 14.2 | −8.2 | 38% | 74.1 / −22.1 |
| | high | 0.59 | 1,254 | 13.6 | −8.1 | 39% | 77.6 / −27.3 |

Each tercile has 153–159 trades.

- **A weak rank correlation is not lower expected profit.** The rank test asks whether a higher ER orders trades
  better, and most trades are small losers, so it follows the typical trade. On means, higher-ER trades did
  better: −1.8, 3.0 and 7.2 bp from the low to the high third in 2020–22, and 10.3, 14.2 and 13.6 bp in 2023–25.
  High-ER entries make bigger trades both ways, with larger wins and larger losses at about the same median, so
  their mean rises while their ranks don't. The decision rule was set on ranks, so it stands. But this check
  doesn't show that ER says nothing about expected profit; the
  [ER vs ATR sizing diagnostic](er_sizing.md) looks at that.
- **Removing the low-ER third after the fact is bookkeeping, not a gate.** It would have saved $108 in 2020–22 and
  given up $1,037 in 2023–25. A real gate would also block bars inside trades, move entries and exits and allow
  re-entries, so its result could be better or worse than this.

## What this means

*Written after the results.*

ER at this horizon measures something close to `nochop`'s persistence. Among trades the two gates already let
through, it doesn't order the trades better. Higher-ER trades did earn more on average, mostly through larger
wins that come with larger losses. That is a question about how big a trade is, not whether to take it.
**No ER gate:** by the rule it copies neither gate, so no replacement, and step 2 fails, so no addition. Whether
ER or volatility should size trades is left to the [sizing diagnostic](er_sizing.md).

## Limitations

- ADX, which the ideas note pairs with ER, isn't tested. It measures directional strength, as `ema_sep`'s margin
  does.
- Only 15m bars and lookbacks of 10 to 80. Step 2 ranks trades that were entered; a real gate would also block
  bars inside trades and move entries, which this check doesn't simulate.
- The same tuning years every earlier study used. A pass would have been weak evidence; a fail on them is still
  informative.

## Reproduction

- **Inputs.** v1 stamp `src/quantlab/configs/research/trend_based_gates_v1.yaml`, at commit `9d1e187`. Another
  session had uncommitted changes to metrics, reports and the explorer at the time, none to the engine, strategy or
  pipeline; those were last changed in `414247d`. Run details: config `fa59ab3aa307`, 5m and 15m data
  `70519237b93a` to 2025-12-31 22:00 UTC, calendar and rates `ab886828771b`.
- **Run.** Use the script below with the repo's venv (`python er_check.py`, about 70 seconds). `REPO` at its top is
  the repo's path, shown here as `<repo>`. It prints every table above, asserts the checks and rewrites three
  files in `raw/`:
  - `er_check_correlations.csv`: step 1, per population, period and lookback.
  - `er_check_prediction.csv`: step 2, per lookback and period, with the pooled row.
  - `er_check_trades.csv`: v1's 938 trades with entry fill and decision times, oz, entry price, net, return,
    ER(10/20/40/80), `ema_sep`'s margin and `nochop`'s count at the decision.

```python
"""Kaufman's Efficiency Ratio against v1's filters and trades. Tuning periods only (2020-22, 2023-25).

Step 1: is ER(40) on 15m bars a copy of ema_sep's or nochop's measure, over the bars the crossover holds long?
Step 2: among v1's trades, does ER(40) at the entry decision rank with the trade's net return?
Writes reports/research/raw/er_check_*.csv and prints the tables in reports/research/er_check.md.
Run with the repo's venv, from anywhere: python er_check.py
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
from quantlab.pipeline import backtest_config, prepare_periods, run_config_periods  # noqa: E402
from quantlab.strategies.gates.filters import EMASeparationGate, NoChopGate  # noqa: E402
from quantlab.strategies.trend_following import TrendStrategy  # noqa: E402

V1 = "src/quantlab/configs/research/trend_based_gates_v1.yaml"
OUT = "reports/research/raw/er_check_"
LOOKBACKS, PRIMARY = [10, 20, 40, 80], 40
PERMS, SEED = 10_000, 42


def to_5m(x: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """A 15m series on 5m bars, as the 15m gates map it: the last 15m bar closed at or before each 5m close."""
    return x.reindex(index).ffill()


def measures(bars15: pd.DataFrame, index: pd.DatetimeIndex, cfg: dict) -> pd.DataFrame:
    gates = {g["gate"]: g["params"] for g in cfg["pipeline"]}
    sp, ncp = gates["ema_sep"], gates["nochop"]
    c = bars15["close"].astype(float).dropna()
    c.index = pd.to_datetime(c.index)
    out = {}
    for n in LOOKBACKS:
        out[f"er{n}"] = to_5m((c - c.shift(n)) / c.diff().abs().rolling(n, min_periods=n).sum(), index)
    ema_f = c.ewm(span=sp["ema_fast"], adjust=False).mean()
    ema_s = c.ewm(span=sp["ema_slow"], adjust=False).mean()
    h, lo, pc = bars15["high"].reindex(c.index), bars15["low"].reindex(c.index), c.shift(1)
    tr = pd.concat([(h - lo).abs(), (h - pc).abs(), (lo - pc).abs()], axis=1).max(axis=1)
    out["sep_margin"] = to_5m((ema_f - ema_s) / tr.rolling(sp["atr_n"], min_periods=sp["atr_n"]).mean(), index)
    above = (c > c.ewm(span=ncp["ema"], adjust=False).mean()).astype(int)
    out["nochop_count"] = to_5m(above.rolling(ncp["lookback"], min_periods=ncp["lookback"]).sum(), index)
    m = pd.DataFrame(out)

    # The recomputed measures must give the gates' own pass/fail on every bar.
    ones = pd.Series(1.0, index=index)
    ctx = {"bars_15m": bars15}
    sep_ok = EMASeparationGate(**sp)(ones, ones, ctx) > 0
    nc_ok = NoChopGate(**ncp)(ones, ones, ctx) > 0
    assert (sep_ok == (m.sep_margin > sp["sep_k"])).all()
    assert (nc_ok == (m.nochop_count >= ncp["min_closes"])).all()
    return m


def trades(df: pd.DataFrame, prices: pd.Series) -> pd.DataFrame:
    """v1's trades from its bar-by-bar backtest: entry fill to exit fill, net = the sum of the engine's P&L."""
    u = df["contract_units"].to_numpy()
    h = np.r_[0.0, u[:-1]]
    entry = (h == 0) & (u != 0)
    tid = np.cumsum(entry)
    inside = (u != 0) | (h != 0)
    g = pd.DataFrame({"tid": tid[inside], "pnl": df["pnl"].to_numpy()[inside]}).groupby("tid").pnl.sum()
    idx = pd.DatetimeIndex(df.index)
    e = np.flatnonzero(entry)
    pos = prices.index.get_indexer(idx[e])
    assert (pos > 0).all()
    t = pd.DataFrame({"trade": tid[e], "entry_ts": idx[e], "decision_ts": prices.index[pos - 1],
                      "oz": np.abs(u[e]), "entry_price": prices.to_numpy()[pos]})
    t["net"] = g.reindex(t.trade).to_numpy()
    t["outcome"] = t.net / (t.oz * t.entry_price)
    return t


def rank_corr(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.corrcoef(pd.Series(x).rank().to_numpy(), pd.Series(y).rank().to_numpy())[0, 1])


def perm_p(x: np.ndarray, y: np.ndarray, groups: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    """Spearman of within-group ranks, and its one-sided p from permutations within groups."""
    rx = pd.Series(x).groupby(groups).rank(pct=True).to_numpy()
    ry = pd.Series(y).groupby(groups).rank(pct=True).to_numpy()
    obs = np.corrcoef(rx, ry)[0, 1]
    blocks = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    hits = 0
    for _ in range(PERMS):
        rp = ry.copy()
        for b in blocks:
            rp[b] = ry[rng.permutation(b)]
        hits += np.corrcoef(rx, rp)[0, 1] >= obs
    return float(obs), (hits + 1) / (PERMS + 1)


def main() -> None:
    cfg = rnd._load_config(V1)
    bt = backtest_config(cfg)
    periods = rnd._tuning_periods(cfg, with_holdout=[])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        prep = prepare_periods(cfg, periods)
        runs = run_config_periods(cfg, prepared=prep)
    print(f"{len(caught)} data warnings (gaps and holidays), as in every v1 run")
    print(rnd._details_line(rnd._run_details(cfg, [prep])))

    bars, alltr = [], []
    for p in prep:
        px = p.prices.dropna().astype(float)
        px.index = pd.to_datetime(px.index)
        m = measures(p.context["bars_15m"], pd.DatetimeIndex(px.index), cfg)
        _, xo = TrendStrategy(cfg["trend"]["fast"], cfg["trend"]["slow"], ma_kind=cfg["trend"]["ma_kind"])._crossover(px)
        live = px.index >= pd.Timestamp(p.start, tz="UTC")
        bars.append(m[live & (xo > 0).to_numpy()].assign(period=p.name))

        df = runs[p.name]
        t = trades(df, px)
        net = df["equity"].iloc[-1] - bt.initial_capital
        assert abs(t.net.sum() - net) < 1e-6, (p.name, t.net.sum(), net)
        t = t.join(m, on="decision_ts")
        g = {x["gate"]: x["params"] for x in cfg["pipeline"]}
        assert (t.sep_margin > g["ema_sep"]["sep_k"]).all() and (t.nochop_count >= g["nochop"]["min_closes"]).all()
        assert (xo.reindex(t.decision_ts).to_numpy() > 0).all()
        print(f"{p.name}: {len(t)} trades, net {t.net.sum():,.2f} = v1's {net:,.2f}; both gates pass at every entry")
        alltr.append(t.assign(period=p.name))
    b, t = pd.concat(bars), pd.concat(alltr, ignore_index=True)

    # Step 1.
    rows = []
    groups = [("crossover-long bars", k, g) for k, g in b.groupby("period")]
    groups += [("v1's entry decisions", k, g) for k, g in t.groupby("period")]
    for where, name, g in groups:
        for n in LOOKBACKS:
            rows.append({"population": where, "period": name, "n": n, "bars": len(g),
                         "rho_sep_margin": rank_corr(g[f"er{n}"], g.sep_margin),
                         "rho_nochop_count": rank_corr(g[f"er{n}"], g.nochop_count)})
    s1 = pd.DataFrame(rows)
    print("\n## Step 1: Spearman of ER(n) with each gate's measure")
    print(s1.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print("\nER(40) quartiles, crossover-long bars vs v1's entry decisions:")
    print(pd.concat({"long bars": b.groupby("period").er40.describe(), "entries": t.groupby("period").er40.describe()})
          [["count", "25%", "50%", "75%"]].round(3).to_string())

    # Step 2.
    rng = np.random.default_rng(SEED)
    rows = []
    for n in LOOKBACKS:
        for name, g in t.groupby("period"):
            rho, p = perm_p(g[f"er{n}"].to_numpy(), g.outcome.to_numpy(), np.zeros(len(g)), rng)
            rows.append({"n": n, "period": name, "trades": len(g), "rho": rho, "p_one_sided": p})
        rho, p = perm_p(t[f"er{n}"].to_numpy(), t.outcome.to_numpy(), t.period.to_numpy(), rng)
        rows.append({"n": n, "period": "pooled", "trades": len(t), "rho": rho, "p_one_sided": p})
    s2 = pd.DataFrame(rows)
    print("\n## Step 2: Spearman of ER(n) at entry with the trade's net return (one-sided p, 10,000 permutations)")
    print(s2.to_string(index=False, float_format=lambda v: f"{v:.4f}"))

    t["tercile"] = t.groupby("period").er40.transform(lambda x: pd.qcut(x, 3, labels=["low", "mid", "high"]))
    terc = t.groupby(["period", "tercile"], observed=True).agg(
        trades=("net", "size"), er40_max=("er40", "max"), net=("net", "sum"),
        mean_return_bp=("outcome", lambda x: 1e4 * x.mean()), median_bp=("outcome", lambda x: 1e4 * x.median()),
        win_rate=("net", lambda x: (x > 0).mean()), mean_win_bp=("outcome", lambda x: 1e4 * x[x > 0].mean()),
        mean_loss_bp=("outcome", lambda x: 1e4 * x[x <= 0].mean()))
    print("\n## Net by ER(40) tercile at entry (for reading, not deciding)")
    print(terc.round(3).to_string())
    yr = t.assign(year=t.entry_ts.dt.year).groupby("year").apply(
        lambda g: rank_corr(g.er40, g.outcome), include_groups=False)
    print("\nSpearman of ER(40) at entry with the trade's return, by entry year:", yr.round(3).to_dict())

    s1.to_csv(OUT + "correlations.csv", index=False, float_format="%.6g")
    s2.to_csv(OUT + "prediction.csv", index=False, float_format="%.6g")
    t.drop(columns="tercile").to_csv(OUT + "trades.csv", index=False, float_format="%.6g")


if __name__ == "__main__":
    main()
```
