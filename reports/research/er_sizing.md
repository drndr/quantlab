# Should ER or volatility size v1's trades?

20 December 2026 · XAUUSD · v1 (frozen stamp) · tuning periods only

## Rules fixed before any run

Written before ATR, MAE or MFE was computed for any trade. What I had already seen, from the
[ER check](er_check.md): ER(40) at entry against each trade's net return. High-ER trades had larger wins and
larger losses, so part of the answer for ER and the absolute return is known in advance.

**Scope.** A diagnostic on frozen v1 (`trend_based_gates_v1.yaml`), 2020–22 and 2023–25, v1's 21-day warm-up.
No sizing experiment, no tuning, no holdout, no change to code or configs.

**Trades.** v1's 938 trades (461 and 477), rebuilt from its backtest as in the ER check. The entry decision is the
5m bar before the entry fill.

**Indicators at the entry decision**, on completed 15m bars given to the 5m bar the way the 15m gates do it:

- **ER(40)**, signed: the net move of the last 40 15m closes ÷ the sum of their absolute moves. The same values as
  in the ER check (the script asserts it).
- **ATR(20), normalized:** the 20-bar mean of the 15m true range (as `ema_sep` computes it) ÷ that bar's close.

**Outcomes**, each divided by the entry fill price, so 1 and 2 oz trades and 2020 and 2025 prices compare:

- **r:** net return, the trade's net P&L ÷ (oz × entry price), after costs and swap.
- **|r|:** its absolute value, how big the trade turned out either way.
- **MAE:** the largest move against the trade, entry price minus the lowest 5m low while held (from the bar after
  the entry fill through the exit fill bar), and 0 if price never went below entry.
- **MFE:** the largest move in its favour, the highest 5m high minus the entry price, likewise.

MAE and MFE are price moves before costs.

**Statistics.** For each outcome, per period:

1. Spearman correlation with ER(40) and, separately, with ATR(20).
2. Partial Spearman correlation of ER with the outcome given ATR, and of ATR given ER. This is the correlation of
   rank residuals after a straight-line fit on the other indicator's rank.
3. The rank R² of the outcome on ATR alone and on ATR plus ER.
4. For r only, on means rather than ranks: a least-squares fit of r (in basis points) on ER and ATR, both
   standardized within the period, giving each one's slope in bp per standard deviation. Sizing scales dollars, so
   the mean is what matters for it, and the ER check showed ranks and means can disagree.

p values are one-sided for a positive relation, from 10,000 permutations within each period (seed 42). For a
partial correlation or a slope, the permuted quantity is the indicator's residual on the other one. Pooled results
use within-period ranks or standardization, with permutations within periods. Each correlation is also computed per
year.

**A relation passes** if it is above 0 in both periods, has a pooled p below 0.05, and is above 0 in at least 4 of
the 6 years.

### Hypotheses

- **H1, ER scales trades:** ER(40) ranks positively with |r|, MAE and MFE.
- **H2, that is volatility:** once ATR is controlled, ER's relation with |r|, MAE and MFE no longer passes, while
  ATR's own relation with them does.
- **H3, conviction:** ER raises the mean return r beyond what ATR explains.

### Decisions

What the result can change is whether a sizing experiment is proposed, and which kind. It would run on
`current.yaml`, within v1's 1–2 oz, and only with the user's go-ahead. v1 already sizes by conviction:
`ema_strength_sizing` gives 2 oz when the 15m EMA gap is wide at entry.

- **Trend-conviction sizing by ER** becomes a candidate if ER's slope on r, with ATR controlled, passes.
- **Risk-normalized sizing by ATR** (less size when ATR is high) becomes a candidate if ATR's relations with |r|
  and with MAE both pass, so a trade's risk can be forecast, and ATR's slope on r, with ER controlled, does not
  pass. If high-ATR trades also earned more on average, cutting them would trade return for risk, which a
  diagnostic can't settle.
- **ER as a risk input:** if ER's partial relations with |r| and MAE given ATR both pass, ER carries risk information
  ATR lacks, and a risk-normalized experiment would include it.
- **Neither:** v1's sizing stays and no sizing experiment is proposed.

Means by tercile of each indicator are reported for reading, not deciding.

## Results

**Checks.** v1's trades sum to its net to the cent ($385.81 and $3,547.80); one 2020–22 trade is still open at the
period end and is marked to market. ER(40) at every entry equals the ER check's value. ER and ATR are almost
unrelated at entry: rank correlation 0.06 (2020–22) and 0.04 (2023–25). ATR(20) at entry has a median of 12 and 11 bp
of price per 15m bar.

### What ER and ATR predict

Rank correlation, 2020–22 / 2023–25, then the pooled one-sided p and the years above 0 out of 6. With 10,000
permutations p can't go below 0.0001, shown as < 0.001.

| Outcome | ER | ER given ATR | ATR | ATR given ER |
|---|---|---|---|---|
| \|r\| | 0.23 / 0.18 (< 0.001, 6) | 0.22 / 0.17 (< 0.001, 5) | 0.17 / 0.19 (< 0.001, 6) | 0.16 / 0.18 (< 0.001, 6) |
| MAE | 0.20 / 0.18 (< 0.001, 6) | 0.19 / 0.18 (< 0.001, 6) | 0.23 / 0.22 (< 0.001, 6) | 0.22 / 0.22 (< 0.001, 6) |
| MFE | 0.20 / 0.10 (< 0.001, 6) | 0.20 / 0.10 (< 0.001, 6) | 0.06 / 0.14 (< 0.001, 6) | 0.05 / 0.13 (0.002, 6) |
| r, ranks | −0.06 / −0.05 (0.95, 0) | −0.06 / −0.05 (0.94, 0) | −0.11 / −0.05 (0.99, 0) | −0.10 / −0.05 (0.99, 0) |
| **r, mean slope (bp per SD)** | | **−0.35 / +2.29 (0.32, 3)** | | **−2.66 / +1.21 (0.63, 3)** |

Rank R² of each outcome, 2020–22 / 2023–25:

| Outcome | ATR alone | ATR and ER | Added by ER |
|---|---|---|---|
| \|r\| | 0.030 / 0.035 | 0.078 / 0.064 | 0.048 / 0.029 |
| MAE | 0.051 / 0.050 | 0.085 / 0.080 | 0.034 / 0.030 |
| MFE | 0.004 / 0.018 | 0.042 / 0.027 | 0.038 / 0.009 |
| r | 0.011 / 0.002 | 0.014 / 0.005 | 0.003 / 0.002 |

- **H1 holds.** ER ranks with |r|, MAE and MFE in both periods and in all six years.
- **H2 is disproved.** Controlling for ATR hardly changes ER's relations, since the two are nearly unrelated.
  ER carries information about a trade's size that ATR doesn't: it adds 0.03–0.05 to the rank R² of |r| and MAE,
  comparable to what ATR explains alone. ATR's own relations pass as well, its MFE relation weakest (0.06 in 2020–22).
- **H3 isn't supported.** ER's mean slope on r, with ATR controlled, is −0.35 and +2.29 bp per SD, pooled p 0.32,
  positive in 3 of 6 years. ATR's is −2.66 and +1.21, pooled p 0.63. That is a lack of evidence, not evidence of no
  effect: the slope's standard error is about 3 bp per SD in each period, so a slope of a few bp would go unseen.
- Together the two indicators explain under a tenth of the rank variation in |r| and MAE. The relations are
  consistent but small.

**Means by third at entry**, in bp of the gold notional, for reading, not deciding:

| Indicator | Period | Third (up to) | Net | r | \|r\| | MAE | MFE |
|---|---|---|---|---|---|---|---|
| ER(40) | 2020–22 | low (0.13) / mid (0.23) / high (0.61) | −108 / 128 / 366 | −1.8 / 3.0 / 7.2 | 26 / 35 / 47 | 22 / 26 / 33 | 34 / 48 / 65 |
| | 2023–25 | low (0.12) / mid (0.22) / high (0.59) | 1,037 / 1,257 / 1,254 | 10.3 / 14.2 / 13.6 | 36 / 42 / 47 | 22 / 24 / 29 | 54 / 60 / 68 |
| ATR(20), bp | 2020–22 | low (10.0) / mid (15.1) / high (42.9) | 83 / 435 / −133 | 1.8 / 7.4 / −0.9 | 29 / 39 / 41 | 20 / 27 / 34 | 41 / 55 / 51 |
| | 2023–25 | low (9.6) / mid (14.0) / high (39.9) | 827 / 1,298 / 1,422 | 9.6 / 14.7 / 13.9 | 33 / 42 / 50 | 20 / 24 / 31 | 48 / 61 / 73 |

**After the results**, to read them (not part of the rules):

- **The higher means of high-ER trades aren't established, nor ruled out.** Split into fifths instead of thirds,
  the mean r jumps around: 1.7, −3.1, 6.8, 9.7 and −1.3 bp in 2020–22; 18.3, 0.5, 20.1, 1.5 and 23.0 in 2023–25.
  r has a standard deviation of 61 and 69 bp, so a fifth's mean has a standard error of 6–7 bp. Differences of
  this size can't be told from chance with these trades.
- **High-ER entries last longer.** ER's rank correlation with holding time is 0.35 and 0.22 (ATR's 0.05 and
  0.15), and holding time's with |r| is 0.26 and 0.40. Part of ER's link to a trade's size runs through how long
  the trade lasts. Holding time isn't known at entry, so this changes the reading, not the sizing question.
- **v1 already holds 2 oz in 93% and 96% of trades.** `ema_strength_sizing` rarely gives 1 oz.

## What this means

*Written after the results.*

1. **ER is a risk signal; as a conviction signal it is unproven.** At entry it forecasts how far a trade will
   swing both ways, and how long it will last, nearly independently of ATR. There is no evidence that it forecasts
   whether the trade earns more, though an effect of a few bp per SD couldn't be detected here. Trend-conviction
   sizing by ER is not supported.
2. **By the rule, risk-normalized sizing becomes a candidate,** with ATR and ER as the risk inputs. Both forecast
   |r| and MAE consistently, and neither shows evidence of forecasting the mean return. Volatility scaling needs no
   return forecast;
   it only tries to keep each trade's risk alike.
3. **The case is weak in practice.** Together the two explain under a tenth of the rank variation in trade
   risk. Within v1's 1–2 oz, with 2 oz on 93–96% of trades, the only possible change is dropping to 1 oz when
   forecast risk is high. In 2023–25 the high-ATR third made the most dollars ($1,422), and the high-ER third about
   as much as the middle one ($1,254 against $1,257). The mean slopes can't tell these differences from chance,
   which doesn't show they are chance; only a backtest can show whether drawdown falls by more than profit.

## Recommendation

One experiment is supported, weakly: **risk-normalized sizing with ATR(20) and ER(40) at entry**, on
`current.yaml`, run only with your go-ahead. It would need a new sizing gate (golden and truncation cases,
GATES.md), a rule fixed in advance from the trailing distribution so no threshold is tuned, and judging on
drawdown and Sharpe in both periods, mirrored gold and shift ranks; holdouts only with your OK. Its realistic
upside is a modestly smaller drawdown at some cost in return. Nothing supports sizing up high-ER trades.

## Limitations

- ER(40) and ATR(20) only, at the settings fixed beforehand.
- MAE and MFE come from 5m highs and lows of the mid, before costs and spread.
- 938 trades on the same tuning years as every earlier study. The relations are consistent but small.
- Partial correlations remove a straight-line relation in ranks; a curved one would remain.
- The permutations shuffle individual trades as if they were independent. Trades close in time share a volatility
  regime and a trend, so they may not be. If they are positively dependent, the p values are too small. The
  year-by-year signs are a partial check, and for |r| and MAE they agree in 5–6 of 6 years.
- This is not a sizing simulation. A sizing rule changes dollars, the drawdown path and margin use, which only a
  backtest shows.

## Reproduction

- **Inputs.** v1 stamp `src/quantlab/configs/research/trend_based_gates_v1.yaml`, at commit `0f85fb9`; the
  engine, strategy and pipeline were last changed in `414247d`. Run details: config `fa59ab3aa307`, 5m and 15m
  data `70519237b93a` to 2025-12-31 22:00 UTC, calendar and rates `ab886828771b`. The 5m highs and lows come from
  the config's 5m OHLC root.
- **Run.** Use the script below with the repo's venv (`python er_sizing.py`, about 70 seconds). `REPO` at its top
  is the repo's path, shown here as `<repo>`. It prints every table above, asserts the checks (including that ER
  matches `er_check_trades.csv` when that file is present) and rewrites three files in `raw/`:
  - `er_sizing_trades.csv`: v1's 938 trades with entry, decision and exit times, oz, entry price, net, r, |r|,
    MAE, MFE, ER(40), ATR(20) ÷ price, and whether the trade was still open at the period end.
  - `er_sizing_stats.csv`: every statistic per outcome, test and scope (each period, pooled, each year), with the
    one-sided p for the periods and pooled.
  - `er_sizing_terciles.csv`: the means by third of each indicator.

```python
"""ER(40) vs ATR(20) at entry against the size and outcome of v1's trades. Tuning periods only (2020-22, 2023-25).

Outcomes per trade, as returns on the gold notional: net return r, |r|, MAE and MFE (5m lows and highs while held).
Spearman and partial Spearman (ER given ATR, ATR given ER), rank R2, and a mean slope of r on both indicators.
Writes reports/research/raw/er_sizing_*.csv and prints the tables in reports/research/er_sizing.md.
Run with the repo's venv, from anywhere: python er_sizing.py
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
from quantlab.data.loaders import load_dukascopy_ohlc  # noqa: E402
from quantlab.pipeline import backtest_config, prepare_periods, run_config_periods  # noqa: E402

V1 = "src/quantlab/configs/research/trend_based_gates_v1.yaml"
OUT = "reports/research/raw/er_sizing_"
ER_CHECK = "reports/research/raw/er_check_trades.csv"
OUTCOMES = ["r", "abs_r", "mae", "mfe"]
PERMS, SEED = 10_000, 42


def to_5m(x: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """A 15m series on 5m bars, as the 15m gates map it: the last 15m bar closed at or before each 5m close."""
    return x.reindex(index).ffill()


def indicators(bars15: pd.DataFrame, index: pd.DatetimeIndex, atr_n: int) -> pd.DataFrame:
    """ER(40) as in the ER check, and ATR(atr_n) as ema_sep computes it, divided by the 15m close."""
    c = bars15["close"].astype(float).dropna()
    c.index = pd.to_datetime(c.index)
    er = (c - c.shift(40)) / c.diff().abs().rolling(40, min_periods=40).sum()
    h, lo, pc = bars15["high"].reindex(c.index), bars15["low"].reindex(c.index), c.shift(1)
    tr = pd.concat([(h - lo).abs(), (h - pc).abs(), (lo - pc).abs()], axis=1).max(axis=1)
    atr = tr.rolling(atr_n, min_periods=atr_n).mean() / c
    return pd.DataFrame({"er40": to_5m(er, index), "atr20n": to_5m(atr, index)})


def trades(df: pd.DataFrame, prices: pd.Series, ohlc: pd.DataFrame) -> pd.DataFrame:
    """v1's trades as in the ER check, plus the exit fill and the excursions while held."""
    u = df["contract_units"].to_numpy()
    h = np.r_[0.0, u[:-1]]
    entry = (h == 0) & (u != 0)
    tid = np.cumsum(entry)
    inside = (u != 0) | (h != 0)
    bars = pd.DataFrame({"tid": tid[inside], "i": np.flatnonzero(inside), "pnl": df["pnl"].to_numpy()[inside]})
    g = bars.groupby("tid")
    idx = pd.DatetimeIndex(df.index)
    e = np.flatnonzero(entry)
    pos = prices.index.get_indexer(idx[e])
    assert (pos > 0).all()
    t = pd.DataFrame({"trade": tid[e], "entry_ts": idx[e], "decision_ts": prices.index[pos - 1],
                      "oz": np.abs(u[e]), "entry_price": prices.to_numpy()[pos]})
    t["net"] = g.pnl.sum().reindex(t.trade).to_numpy()
    last = g.i.max().reindex(t.trade).to_numpy()  # exit fill bar, or the period's last bar if still open
    t["exit_ts"] = idx[last]
    t["open_at_end"] = u[last] != 0
    lo = ohlc["low"].reindex(idx).to_numpy()
    hi = ohlc["high"].reindex(idx).to_numpy()
    mae, mfe = [], []
    for a, b, p in zip(e, last, t.entry_price.to_numpy()):
        mae.append(max(0.0, p - lo[a + 1: b + 1].min()) / p)
        mfe.append(max(0.0, hi[a + 1: b + 1].max() - p) / p)
    t["r"] = t.net / (t.oz * t.entry_price)
    t["abs_r"], t["mae"], t["mfe"] = t.r.abs(), mae, mfe
    return t


def resid(x: np.ndarray, z: np.ndarray | None) -> np.ndarray:
    """x minus its straight-line fit on z (or minus its mean when z is None)."""
    if z is None:
        return x - x.mean()
    a = np.c_[np.ones(len(z)), z]
    return x - a @ np.linalg.lstsq(a, x, rcond=None)[0]


def test(t: pd.DataFrame, x: str, y: str, z: str | None, kind: str, rng: np.random.Generator) -> tuple[float, float]:
    """Within-period statistic for indicator x and outcome y given indicator z, with its one-sided permutation p.

    kind "rank": correlation of rank residuals (Spearman, or partial Spearman when z is given).
    kind "mean": least-squares slope of y on x, x and z standardized within the period (bp per SD of x).
    """
    ex, ey, blocks = [], [], []
    start = 0
    for _, g in t.groupby("period"):
        if kind == "rank":
            gx, gy = g[x].rank().to_numpy(), g[y].rank().to_numpy()
            gz = g[z].rank().to_numpy() if z else None
            ex.append(resid(gx, gz)), ey.append(resid(gy, gz))
        else:
            std = lambda s: ((s - s.mean()) / s.std()).to_numpy()  # noqa: E731
            ex.append(resid(std(g[x]), std(g[z]) if z else None)), ey.append(1e4 * g[y].to_numpy())
        blocks.append(np.arange(start, start + len(g)))
        start += len(g)
    ex, ey = np.concatenate(ex), np.concatenate(ey)

    def stat(v: np.ndarray) -> float:
        return float(np.corrcoef(v, ey)[0, 1]) if kind == "rank" else float(v @ ey / (v @ v))

    obs, hits = stat(ex), 0
    for _ in range(PERMS):
        v = ex.copy()
        for b in blocks:
            v[b] = ex[rng.permutation(b)]
        hits += stat(v) >= obs
    return obs, (hits + 1) / (PERMS + 1)


def rank_r2(g: pd.DataFrame, y: str, cols: list[str]) -> float:
    a = np.c_[np.ones(len(g)), g[cols].rank().to_numpy()]
    ry = g[y].rank().to_numpy()
    res = ry - a @ np.linalg.lstsq(a, ry, rcond=None)[0]
    return 1 - res.var() / ry.var()


def main() -> None:
    cfg = rnd._load_config(V1)
    bt = backtest_config(cfg)
    atr_n = {g["gate"]: g["params"] for g in cfg["pipeline"]}["ema_sep"]["atr_n"]
    periods = rnd._tuning_periods(cfg, with_holdout=[])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        prep = prepare_periods(cfg, periods)
        runs = run_config_periods(cfg, prepared=prep)
    print(f"{len(caught)} data warnings (gaps and holidays), as in every v1 run")
    print(rnd._details_line(rnd._run_details(cfg, [prep])))

    alltr = []
    for p in prep:
        px = p.prices.dropna().astype(float)
        px.index = pd.to_datetime(px.index)
        ohlc = load_dukascopy_ohlc(symbol=cfg["symbol"], start=p.load_start, end=p.end, root=cfg["roots"]["root_5m_ohlc"])
        assert np.allclose(ohlc.close.reindex(px.index).to_numpy(), px.to_numpy())
        df = runs[p.name]
        t = trades(df, px, ohlc).join(indicators(p.context["bars_15m"], pd.DatetimeIndex(px.index), atr_n), on="decision_ts")
        net = df["equity"].iloc[-1] - bt.initial_capital
        assert abs(t.net.sum() - net) < 1e-6 and t[["er40", "atr20n", "mae", "mfe"]].notna().all().all()
        print(f"{p.name}: {len(t)} trades, net {t.net.sum():,.2f} = v1's {net:,.2f}, open at the end: {int(t.open_at_end.sum())}")
        alltr.append(t.assign(period=p.name))
    t = pd.concat(alltr, ignore_index=True)
    t["year"] = t.entry_ts.dt.year
    if os.path.exists(ER_CHECK):  # the same ER as the ER check
        old = pd.read_csv(ER_CHECK)
        assert np.allclose(old.er40.to_numpy(), t.er40.to_numpy(), rtol=1e-5) and (old.trade.to_numpy() == t.trade.to_numpy()).all()
        print("ER(40) at entry matches the ER check's trades")
    print("Spearman of ER(40) with ATR(20) at entry:", t.groupby("period").apply(
        lambda g: round(g.er40.rank().corr(g.atr20n.rank()), 3), include_groups=False).to_dict())

    rng = np.random.default_rng(SEED)
    specs = [("rho_er", "er40", None, "rank"), ("rho_atr", "atr20n", None, "rank"),
             ("partial_er", "er40", "atr20n", "rank"), ("partial_atr", "atr20n", "er40", "rank")]
    rows = []
    for y in OUTCOMES:
        for name, x, z, kind in specs + ([("slope_er_bp", "er40", "atr20n", "mean"), ("slope_atr_bp", "atr20n", "er40", "mean")] if y == "r" else []):
            for scope, g in list(t.groupby("period")) + [("pooled", t)]:
                v, pv = test(g, x, y, z, kind, rng)
                rows.append({"outcome": y, "test": name, "scope": scope, "value": v, "p_one_sided": pv})
            for yr, g in t.groupby("year"):  # per year: the statistic only, no p
                gx, gy = g[x].rank().to_numpy(), g[y].rank().to_numpy()
                if kind == "rank":
                    gz = g[z].rank().to_numpy() if z else None
                    val = float(np.corrcoef(resid(gx, gz), resid(gy, gz))[0, 1])
                else:
                    std = lambda s: ((s - s.mean()) / s.std()).to_numpy()  # noqa: E731
                    ex = resid(std(g[x]), std(g[z]))
                    val = float(ex @ (1e4 * g[y].to_numpy()) / (ex @ ex))
                rows.append({"outcome": y, "test": name, "scope": str(yr), "value": val, "p_one_sided": np.nan})
    st = pd.DataFrame(rows)
    years = [str(y) for y in sorted(t.year.unique())]
    wide = st[st.scope.isin(["2020-2022", "2023-2025", "pooled"])].pivot_table(
        index=["outcome", "test"], columns="scope", values=["value", "p_one_sided"], sort=False)
    wide["years_above_0"] = st[st.scope.isin(years)].groupby(["outcome", "test"], sort=False).value.apply(lambda v: int((v > 0).sum()))
    print("\n## Statistics (value; one-sided p for > 0; years above 0 of 6)")
    print(wide.round(4).to_string())
    print("\n## By year")
    print(st[st.scope.isin(years)].pivot_table(index=["outcome", "test"], columns="scope", values="value", sort=False).round(3).to_string())

    r2 = []
    for (period, g) in t.groupby("period"):
        for y in OUTCOMES:
            a, b = rank_r2(g, y, ["atr20n"]), rank_r2(g, y, ["atr20n", "er40"])
            r2.append({"period": period, "outcome": y, "r2_atr": a, "r2_atr_er": b, "added_by_er": b - a,
                       "r2_er": rank_r2(g, y, ["er40"])})
    print("\n## Rank R2 of each outcome")
    print(pd.DataFrame(r2).round(4).to_string(index=False))

    terc = []
    for ind in ["er40", "atr20n"]:
        q = t.groupby("period")[ind].transform(lambda s: pd.qcut(s, 3, labels=["low", "mid", "high"]))
        a = t.assign(third=q).groupby(["period", "third"], observed=True).agg(
            trades=("r", "size"), upper=(ind, "max"), net=("net", "sum"), r_bp=("r", lambda s: 1e4 * s.mean()),
            abs_r_bp=("abs_r", lambda s: 1e4 * s.mean()), mae_bp=("mae", lambda s: 1e4 * s.mean()),
            mfe_bp=("mfe", lambda s: 1e4 * s.mean()), share_2oz=("oz", lambda s: (s == 2).mean()))
        terc.append(a.reset_index().assign(indicator=ind))
    terc = pd.concat(terc, ignore_index=True)
    print("\n## Means by third of each indicator at entry (bp of the gold notional; for reading, not deciding)")
    print(terc.round(3).to_string(index=False))

    # Added after the results, to read them: not part of the rules.
    print("\n## After the results")
    t["hold_h"] = (t.exit_ts - t.entry_ts).dt.total_seconds() / 3600
    for period, g in t.groupby("period"):
        fifths = (1e4 * g.r.groupby(pd.qcut(g.er40, 5, labels=False)).mean()).round(1).tolist()
        print(f"{period}: mean r by ER fifth (bp) {fifths}; sd of r {1e4 * g.r.std():.1f} bp;"
              f" rank corr with holding hours: ER {g.er40.rank().corr(g.hold_h.rank()):.3f},"
              f" ATR {g.atr20n.rank().corr(g.hold_h.rank()):.3f}, |r| {g.abs_r.rank().corr(g.hold_h.rank()):.3f};"
              f" 2 oz share {(g.oz == 2).mean():.3f}; ATR median {1e4 * g.atr20n.median():.1f} bp,"
              f" thirds up to {(1e4 * g.atr20n.quantile([1 / 3, 2 / 3, 1])).round(1).tolist()}")

    t.drop(columns=["year", "hold_h"]).to_csv(OUT + "trades.csv", index=False, float_format="%.6g")
    st.to_csv(OUT + "stats.csv", index=False, float_format="%.6g")
    terc.to_csv(OUT + "terciles.csv", index=False, float_format="%.6g")


if __name__ == "__main__":
    main()
```
