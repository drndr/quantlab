# London PM fix bounce (`fix_bounce`) and `trend_based_gates_v5`

20 December 2026 · XAUUSD · `v4` (`current.yaml`) vs. `trend_based_gates_v5` · tuning 2020–25, holdouts 2019 & 2026

**`v5` is rejected and `current.yaml` stays `v4`.** Adding a high-volatility long overlay (`15:05 → 15:30` `Europe/London`, prior-day 10d NY trading-day vol ≥ 16%) beat `v4` across the 2020–25 tuning periods (+433.86% vs. +394.24%, shallower max drawdown in both periods, higher Sharpe through 3× spread), and standalone `15:05 → 15:30` ranked #1 of 47 open 25-minute London slots. However, the 2020–25 gain was heavily concentrated (2020 and 2025 supplied 97.7% of the incremental P&L, and dropping the five best incremental days in 2020–22 flipped that period's advantage to −\$8.84), the window and volatility filter were discovered in-sample on 2020–25, and the frozen stamp failed on the 2026 holdout (+94.43%, −34.59% MDD vs. `v4`'s +149.32%, −18.27% MDD).

---

## 1. Economic context and hypothesis

- **What Nilsson (2015, SSRN 2657767) actually shows:** *Did the New Fix, Fix the Fix?* examines intraday precious-metal futures around the 2015 switch from telephonic London fixes to ICE's electronic LBMA auctions (10:30 AM and 15:00 PM `Europe/London`). Nilsson reports persistent negative pre-auction pressure outside active US hours (AM fix) and no obvious persistent directional pressure during active US hours (PM fix). **Nilsson does not establish a persistent afternoon bounce.**
- **Auction mechanics:** The LBMA Gold Price PM auction starts at **15:00 London** and clears in 45-second electronic rounds with **variable duration** (often a few minutes, longer when order imbalances are large).
- **Working hypothesis (unverified):** Concentrated selling or hedging into the 15:00 London auction creates temporary downward price pressure, and once the auction clears (~15:05), dealer inventory unwind could produce a short-lived upward bounce (`15:05 → 15:30`), amplified during elevated volatility regimes. The inventory-unwind mechanism is presented strictly as a **hypothesis**, not an established fact.

---

## 2. Tuning diagnostics (2020–25, 1,549 trading days)

### 2.1 Intraday 1-minute auction-bell drops & DST controls (Dukascopy 1m, 2020–25)

| Window (`Europe/London`) | Side | 2020–22 | 2023–25 | 2020–25 (*t*-stat) | GMT / BST (or DST mismatch control) |
|---|---|---:|---:|---|---|
| AM `10:28 → 10:31` | Short | +1.41 bp (*t* = 7.41) | +1.05 bp (*t* = 6.99) | +1.23 bp (*t* = 10.15) | GMT −1.28 / BST −1.20; summer 10:30 UTC placebo −0.09 bp (*t* = −0.97) |
| PM `14:59 → 15:05` | Short | +1.81 bp (*t* = 3.50) | +1.50 bp (*t* = 2.99) | +1.65 bp (*t* = 4.60) | US/UK mismatch (*n* = 104): 15:00 Lon −3.95 bp (*t* = −2.77) vs. 10:00 NY +0.98 bp |
| PM `15:05 → 15:30` | **Long** | +1.68 bp (*t* = 1.95) | +1.20 bp (*t* = 1.61) | +1.44 bp (*t* = 2.53) | Trailing `vol20 ≥ 16%` (*n* = 329): +3.66 bp (*t* = 2.25; +3.92 / +3.42) |

At AM `10:28–10:31` and PM `14:59–15:05`, Dukascopy `bid` and `ask` move identically (not a spread/mid artifact). Because `quantlab` is long-only, only the weaker post-PM long window (`15:05 → 15:30`) was tested as an overlay.

### 2.2 Archived IC Markets Demo spreads (spreads only; no 2026 returns inspected)

Across 225 days / 256,351 one-minute bars of `ICMarketsEU-Demo` ticks (2026-03-31 to 2026-12-18):
- Overall mean spread: **\$0.086/oz** (median \$0.080, 0.14× Dukascopy's \$0.630 on shared minutes).
- At `15:01` London (auction bell), 1m max spread spikes to \$0.450 (1,402 ticks/min). By **`15:05`** (\$0.085, med \$0.080) and **`15:30`** (\$0.072, med \$0.070), spreads average **\$0.079/oz**, matching `current.yaml`'s configured \$0.08/oz. Live Raw Spread quotes and real fill slippage remain unmeasured.

### 2.3 47-slot clock comparison (standalone 25-min 2 oz long, \$0.08 spread)

Across all 47 open half-hour London slots (5m bars, `lag=1`, FOMC respected):
- **Unconditional:** `15:05 → 15:30` ranked **#1 / 47** in 2020–22 (+20.11%), **#1 / 47** in 2023–25 (+28.54%), and **#1 / 47** total (+48.65% vs. #2 `21:35` at +2.13%).
- **High-vol (`vol20 ≥ 16%`):** `15:05 → 15:30` ranked **#2 / 47** in 2020–22 (+12.50%), **#1 / 47** in 2023–25 (+24.08%), and **#1 / 47** total (+36.57% vs. #2 `16:05` at +20.67%).

### 2.4 Volatility plateau, spread stress & paired bootstrap (`fix_bounce` before `time_filter` & `shock_exit`)

Every cell of `vol_days` ∈ {10, 14, 20} × `min_vol_pct` ∈ {12, 14, 16, 18, 20} (with `start_hhmm="15:00"`, `duration_minutes=25`, `warmup_days=21`) beat `v4` on return and NY 17:00 Sharpe in both tuning periods. Selected the zero-cold-start plateau center **`vol_days=10, min_vol_pct=16.0`** (stamped as `trend_based_gates_v5.yaml`):

| Spread (RT cost/oz) | `v4` 2020–22 / 2023–25 (Sharpe) | `v5` 2020–22 / 2023–25 (Sharpe) | `v5` MDD 2020–22 / 2023–25 |
|---|---|---|---|
| **\$0.08** (\$0.15) | +40.43% / +353.81% (0.65 / 2.28) | **+55.07% / +378.79% (0.84 / 2.38)** | **−15.09% / −13.67%** *(v4: −15.64 / −14.68)* |
| **\$0.15** (\$0.22) | +33.99% / +347.13% (0.56 / 2.23) | +46.44% / +369.97% (0.73 / 2.31) | −17.83% / −14.31% |
| **\$0.25** (\$0.32) | +24.78% / +337.59% (0.43 / 2.16) | +34.11% / +357.37% (0.56 / 2.22) | −21.89% / −15.33% |

- **Paired circular block bootstrap** (5,000 draws, 20 NY days, `v5 − v4`):
  - `2020–22`: ΔSharpe = **+0.193**, 95% CI `[−0.060, +0.460]`, *P*(ΔSR > 0) = 0.924.
  - `2023–25`: ΔSharpe = **+0.097**, 95% CI `[−0.135, +0.340]`, *P*(ΔSR > 0) = 0.785.
  - Neither period's 95% CI excludes zero.

### 2.5 Profit concentration (2020–25)

Incremental net P&L of `v5 − v4` by calendar year (total **+\$396.20** across 322 active days):

| 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2020 + 2025 share |
|---:|---:|---:|---:|---:|---:|---:|
| +\$141.81 | −\$32.58 | +\$37.12 | +\$40.07 | −\$35.65 | +\$245.43 | **+\$387.24 (97.7%)** |

- **2020–22 (+\$146.36 over 163 active days, 55.8% win):** The top 5 incremental days (`2020-03-16` +\$56.97, `2022-11-08` +\$38.74, `2020-09-08` +\$23.12, `2020-08-20` +\$18.82, `2020-08-21` +\$17.54) sum to **+\$155.19**; removing them flips 2020–22's advantage to **−\$8.84**.
- **2023–25 (+\$249.85 over 159 active days, 58.5% win):** The top 5 incremental days sum to **+\$150.89** (60.4%); removing them leaves **+\$98.95**.

---

## 3. Statistical honesty: multiple testing & selection bias

The `15:05 → 15:30` window and the `vol_days=10, min_vol_pct=16%` cutoff were **not** preregistered before inspecting 2020–25:
1. Initial exploration inspected multiple pre/post windows around both 10:30 and 15:00 London, conditional dip-fading, and volatility terciles on 2020–25 before zooming in on `15:05 → 15:30` in high-vol regimes. Raw *t*-stats and the #1/47 rank therefore suffer from **multiple-testing and selection bias**.
2. The `vol_days × min_vol_pct` plateau was evaluated on the **same 2020–25 data** used to select the `15:05 → 15:30` window; a smooth volatility plateau shows low threshold sensitivity *conditional on the already-selected window*, **not** independent validation of the clock window itself.
3. Paired bootstrap CIs for ΔSharpe cross zero in both tuning periods, and 97.7% of the tuning gain comes from just two high-volatility years (2020 and 2025).

---

## 4. Holdout evaluation (2019 & 2026)

Frozen `trend_based_gates_v5.yaml` vs. `trend_based_gates_v4.yaml` on identical data through 2026-12-18 (NY 17:00 Sharpe):

| Period | `v4` Return (MDD), Sharpe | `v5` Return (MDD), Sharpe | `v5 − v4` |
|---|---|---|---|
| **2019** | −4.63% (−20.92%), −0.23 | −4.65% (−21.00%), −0.22 | −\$0.14 (24 active days, 41.7% win) |
| **2026** | **+149.32% (−18.27%), 2.17** | **+94.43% (−34.59%), 1.59** | **−\$548.91** (175 active days, 46.3% win) |

In 2026, sustained high volatility at \$4,000+ gold triggered `fix_bounce` on 175 non-June days. `v5` underperformed `v4` in **8 of 11 active months** (Nov −\$355.9, Jan −\$128.5, Feb −\$121.3, Dec −\$69.3, Mar −\$47.9, Jul −\$42.7, Sep −\$31.0, Oct −\$20.1; positive only in May +\$165.8, Apr +\$100.1, Aug +\$1.9) and pushed max drawdown past −34%.

**Decision:** Reject `v5`; keep `v4` in `current.yaml`. Keep `fix_bounce` as a tested, registered gate and `trend_based_gates_v5.yaml` stamped for Explorer comparison.

---

## 5. Reproduction

### CLI (tuning & holdout verification)

```bash
# Tuning periods only (2020-22 and 2023-25)
quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v5.yaml --format text

# Holdouts (same data for v4 and v5)
quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v4.yaml --with-holdout 2019 2026 --format text
quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v5.yaml --with-holdout 2019 2026 --format text

# Spread stress (v5 at $0.08, $0.15, $0.25/oz spread = spread_per_lot 4.0, 7.5, 12.5)
quantlab-rnd sweep --sweep <(printf "base: src/quantlab/configs/research/trend_based_gates_v5.yaml\ngrid:\n  costs.spread_per_lot: [4.0, 7.5, 12.5]\n") --per-period --format text
```

### Python reproduction (auction stats, 47-slot comparison, vol sweep, paired bootstrap, concentration)

Save as `repro_fix_bounce_v5.py` and run from the repo root (`python repro_fix_bounce_v5.py`; tuning 2020–25 only):

```python
import copy, datetime as dt, glob
from pathlib import Path
import numpy as np, pandas as pd, polars as pl, yaml
from quantlab.engine.metrics import daily_returns_from_equity, max_drawdown_percent, sharpe, sharpe_from_returns
from quantlab.pipeline import backtest_config, prepare_periods, run_config_periods

ROOT = Path(".")
PERIODS = [("2020-2022", dt.date(2020, 1, 1), dt.date(2022, 12, 31)),
           ("2023-2025", dt.date(2023, 1, 1), dt.date(2025, 12, 31))]
c4 = yaml.safe_load((ROOT / "src/quantlab/configs/research/trend_based_gates_v4.yaml").read_text())
c5 = yaml.safe_load((ROOT / "src/quantlab/configs/research/trend_based_gates_v5.yaml").read_text())
prep = prepare_periods(c5, periods=PERIODS)

# 1) v4 vs v5 tuning, profit concentration & paired block bootstrap (5000 draws, 20 NY days)
b4, b5 = run_config_periods(c4, prepared=prep), run_config_periods(c5, prepared=prep)
yrs = {}
for k in ("2020-2022", "2023-2025"):
    d = b5[k]["pnl"] - b4[k]["pnl"]
    nz = d.groupby(d.index.normalize()).sum()
    nz = nz[nz.abs() > 1e-9]
    top5 = nz.nlargest(5).sum()
    r0, r1 = daily_returns_from_equity(b4[k]["equity"]), daily_returns_from_equity(b5[k]["equity"])
    a, b = r0.to_numpy(), r1.reindex(r0.index).to_numpy()
    rng, n, bs = np.random.default_rng(42), len(a), 20
    nb = int(np.ceil(n / bs))
    diffs = [sharpe_from_returns(b[i]) - sharpe_from_returns(a[i])
             for i in (np.concatenate([np.arange(s, s + bs) % n for s in rng.integers(0, n, nb)])[:n] for _ in range(5000))]
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    print(f"{k}: delta=${d.sum():+.2f}, ex_top5=${d.sum()-top5:+.2f}, dSR={sharpe(b5[k]['equity'])-sharpe(b4[k]['equity']):+.3f} 95%CI=[{lo:+.3f},{hi:+.3f}] P(>0)={(np.array(diffs)>0).mean():.3f}")
    for y, g in d.groupby(d.index.year): yrs[int(y)] = float(g.sum())
print("By year:", {y: round(v, 2) for y, v in sorted(yrs.items())}, f"| 2020+2025={(yrs[2020]+yrs[2025])/sum(yrs.values())*100:.1f}%")

# 2) Volatility plateau sweep (vol_days x min_vol_pct)
for vd in (10, 14, 20):
    for mv in (12.0, 14.0, 16.0, 18.0, 20.0):
        cfg = copy.deepcopy(c5)
        cfg["pipeline"][2]["params"].update(vol_days=vd, min_vol_pct=mv)
        bts = run_config_periods(cfg, prepared=prep)
        s = {k: ((bt["equity"].iloc[-1]/1000-1)*100, max_drawdown_percent(bt["equity"]), sharpe(bt["equity"])) for k, bt in bts.items()}
        print(f"vd={vd:2d} mv={mv:4.1f}% | 20-22 {s['2020-2022'][0]:+.2f}%({s['2020-2022'][1]:+.2f}%) SR {s['2020-2022'][2]:.2f} | 23-25 {s['2023-2025'][0]:+.2f}%({s['2023-2025'][1]:+.2f}%) SR {s['2023-2025'][2]:.2f}")

# 3) 47-slot standalone clock comparison (25m long, 2 oz, FOMC respected, $0.08 spread)
from quantlab.engine.backtest import backtest_positions_account_margin
from quantlab.engine.swap import load_fed_funds, long_swap_per_oz
from quantlab.paths import FED_FUNDS
from quantlab.pipeline import decision_allow_mask
from quantlab.strategies.gates import FixBounceGate

bt_cfg, rates = backtest_config(c5), load_fed_funds(FED_FUNDS)
prep35 = prepare_periods(c5, periods=PERIODS, warmup_days=35)
fomc = {p.name: decision_allow_mask(pd.DatetimeIndex(p.prices.index), p.load_start or p.start, p.end,
        cfg={"time_filter": {"events": c5["time_filter"]["events"]}}, lag=bt_cfg.lag) for p in prep35}
px_ev = {p.name: p.prices[p.prices.index >= pd.Timestamp(p.start, tz="UTC")] for p in prep35}
swaps = {k: long_swap_per_oz(px.dropna(), over_fed_funds=bt_cfg.swap_long_over_fed_funds, rates=rates) for k, px in px_ev.items()}
for mv in (0.0, 16.0):
    rows = []
    for h in range(24):
        for m in (0, 30):  # decision starts 00:00..23:30 -> executes 00:05..23:35 (lag=1)
            g = FixBounceGate(start_hhmm=f"{h:02d}:{m:02d}", duration_minutes=25, vol_days=20, min_vol_pct=mv, size=1.0)
            pnls, trs = {}, 0
            for p in prep35:
                sig = g(pd.Series(0.0, index=p.prices.index), p.prices).where(fomc[p.name], 0.0) * 2.0
                bt = backtest_positions_account_margin(prices=px_ev[p.name], positions_size=sig,
                    fee_per_lot=bt_cfg.fee_per_lot, spread_per_lot=bt_cfg.spread_per_lot, swap_per_unit=swaps[p.name])
                pnls[p.name] = (bt["equity"].iloc[-1] / 1000.0 - 1.0) * 100.0
                trs += int(((bt["position"] > 0) & (~(bt["position"] > 0).shift(1, fill_value=False))).sum())
            if trs > 100:
                rows.append((f"{h:02d}:{m+5:02d}", pnls["2020-2022"], pnls["2023-2025"], pnls["2020-2022"] + pnls["2023-2025"]))
    df_s = pd.DataFrame(rows, columns=["exec_start", "p1", "p2", "tot"]).sort_values("tot", ascending=False)
    print(f"47-slot min_vol={mv}% top 3:\n", df_s.head(3).to_string(index=False))

# 4) 1-minute auction-bell check (AM 10:28->10:31 & PM 14:59->15:05 & 15:05->15:30 Europe/London, 2020-25)
files = [f for y in range(2020, 2026) for f in sorted(glob.glob(f"data/dukascopy_1m/XAUUSD/{y}/*.parquet"))]
df1m = pl.scan_parquet(files).select(["ts", "close", "bid_close", "ask_close"]).sort("ts").collect().to_pandas()
ts = (pd.to_datetime(df1m["ts"], utc=True) + pd.Timedelta(minutes=1)).as_unit("ns").asi8
px = df1m["close"].to_numpy()
dates = pd.bdate_range("2020-01-01", "2025-12-31")
for lbl, h, m, a, b in [("AM 10:28->10:31", 10, 30, -2, 1), ("PM 14:59->15:05", 15, 0, -1, 5), ("PM 15:05->15:30", 15, 0, 5, 30)]:
    f0 = pd.DatetimeIndex([pd.Timestamp(d.year, d.month, d.day, h, m, tz="Europe/London").tz_convert("UTC") for d in dates]).as_unit("ns")
    p = {}
    for off in (a, b):
        t = (f0 + pd.Timedelta(minutes=off)).as_unit("ns").asi8
        idx = np.searchsorted(ts, t, side="right") - 1
        ok = (idx >= 0) & ((t - ts[np.maximum(idx, 0)]) <= 5 * 60 * 10**9)
        p[off] = np.where(ok, px[np.maximum(idx, 0)], np.nan)
    r = pd.Series((p[b] / p[a] - 1.0) * 1e4).dropna()
    print(f"{lbl}: n={len(r)}, mean={r.mean():+.2f}bp, t={r.mean()/(r.std(ddof=1)/np.sqrt(len(r))):+.2f}")
```
