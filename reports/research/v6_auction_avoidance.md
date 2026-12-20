# Avoiding LBMA auction selling pressure (v6 study)

20 December 2026 · XAUUSD · `v4` (`trend_based_gates_v4.yaml`) vs. London auction avoidance (`v6`) · tuning 2020–25, frozen holdouts 2019 & 2026 (now spent)

**Summary:**
- **Tuning verdict (pre-holdout):** Based on 2020–25 alone, we recommended rejecting and keeping `v4`. **PM `14:55–15:05`** hurt 2020–22 (−8.99pp, rank 113/139), **suppressing new entries only** was a near no-op (+0.00pp AM, +0.98pp PM), and **AM `10:25–10:35` forced-flat** — despite ranking **#1 / 139** on the 24h placebo (+18.22pp) — failed preregistered criteria S1 (2023–25 MDD −0.68pp deeper) and S4 (2023–24 ex-2025 = −\$17.45) while adding +35.9% turnover (+337 trades).
- **Frozen holdout update (run at user request, no tuning):** `v4` lost money **gross** inside AM `10:25–10:35` in **both holdouts** as well (**8 of 8 consecutive years, 2019–2026**). In **`2019`** (~\$1,400 gold), the gross bleed (−\$8.13) was smaller than \$14.70 extra round-trip costs → net **−\$6.57** (−0.66pp, ΔSR −0.044). In **`2026`** (to 18 Dec, ~\$4,000+ gold), the gross bleed reached **−\$208.14** across 49 days → net **+\$193.44** (+19.34pp: **+168.66% vs. +149.32%**), **77.6% win rate** (38/49 days), positive in **9 of 11 active months**, ex-top-5 **+\$83.00**, paired bootstrap 95% CIs excluding zero on both ΔPnL `[+\$39.7, +\$354.4]` and ΔSharpe +0.138 `[+0.018, +0.307]`, and resilient through \$0.25/oz spread (\$0.32/oz all-in RT: +17.68pp, ΔSR +0.127). PM `14:55–15:05` failed 2026 (−9.04pp).
- **Decision:** Implemented as `clock_block` (`src/quantlab/strategies/gates/filters.py`, placed after `shock_exit`), stamped as `trend_based_gates_v6.yaml`, added to the Explorer (`reports/research/trend_based_gates_v6*.html`), and **promoted to `current.yaml`** (`current*.html` refreshed; `trend_based_gates_v4.yaml` preserved as fallback). **Candid process caveat:** because pre-holdout tuning failed S1 (2023–25 MDD −0.68pp deeper) and S4 (2023–24 ex-2025 −\$17.45), promotion relied in part on the frozen 2026 holdout (so both holdouts influenced adoption and are now spent; the `ICMarketsEU-Demo` broker feed check confirms data consistency across the same 2026 market events rather than an independent sample). Live Raw Spread slippage at `10:25` and `10:35` London remains a monitored assumption; revert to `v4` if live all-in round-trip friction on incremental fills exceeds ~\$0.27/oz (i.e., ~\$0.20/oz effective spread or +\$0.06/oz/side extra slippage above the configured \$0.08/oz spread / \$0.15/oz all-in RT).

> [!IMPORTANT]
> **Exploratory research & holdout disclosure:** Both auction-bell drops (`10:28→10:31` −1.23 bp, `14:59→15:05` −1.65 bp) were discovered on 2020–25 during the `v5` study. Every 2020–25 tuning statistic below — including the #1/139 placebo rank — is exploratory and conditional on prior inspection of 2020–25. The 2019 and 2026 holdouts in Section 5 were frozen evaluations when run at user request, but subsequently influenced adoption and are now spent.

---

## 1. Phase 1 — Attribution on `v4` (2020–22 & 2023–25)

Baseline `v4` (`trend_based_gates_v4.yaml`, constant 2 oz, \$0.08/oz spread + \$0.07/oz commission = \$0.15/oz or \$0.30/trade all-in round-trip):
- **2020–22** (775 London weekdays): net **+\$404.33** (+40.43%), gross +\$588.36, 461 trades, MDD −15.64%, NY Sharpe 0.65.
- **2023–25** (774 London weekdays): net **+\$3,538.08** (+353.81%), gross +\$3,953.04, 477 trades, MDD −14.68%, NY Sharpe 2.28.

Actual `v4` exposure and gross mark-to-market P&L inside the executable London windows (`10:25–10:35` = 5m bars closing `10:30` & `10:35`; `14:55–15:05` = bars closing `15:00` & `15:05`):

| Window (`Europe/London`) | Period | Held days (% of days) | Mid-trade / Edge | New entries | `v4` Gross P&L (\$/day) | Est. RT @ \$0.15/oz | Max recoverable net |
|---|---|---:|---:|---:|---:|---:|---:|
| **AM `10:25–10:35`** | 2020–22 | 150 (19.4%) | 146 / 4 | 0 | **−\$117.44** (−\$0.783) | \$45.00 | **+\$72.44** |
| **AM `10:25–10:35`** | 2023–25 | 194 (25.1%) | 191 / 3 | 0 | **−\$165.82** (−\$0.855) | \$58.20 | **+\$107.62** |
| AM `10:25–10:30` (1b) | 20–22 / 23–25 | 150 / 194 | — | 0 / 0 | −\$72.84 / −\$103.15 | \$45.0 / \$58.2 | +\$27.84 / +\$44.95 |
| AM `10:30–10:35` (1b) | 20–22 / 23–25 | 148 / 193 | — | 0 / 0 | −\$44.60 / −\$62.67 | \$44.4 / \$57.9 | +\$0.20 / +\$4.77 |
| **PM `14:55–15:05`** | 2020–22 | 167 (21.5%) | 159 / 8 | 1 | **+\$42.18** (+\$0.253) | \$50.10 | **−\$92.28** |
| **PM `14:55–15:05`** | 2023–25 | 190 (24.5%) | 184 / 6 | 4 | **−\$111.28** (−\$0.586) | \$57.00 | **+\$54.28** |

### Consistency splits (by year, GMT/BST, and trailing 10-day volatility)

- **AM `10:25–10:35` (`v4` held days):**
  - **By year (gross, avg \$/day & bp on `v4`-held days):** `2020`: −\$71.2 (*n*=53, −\$1.34/d, **−3.52 bp**), `2021`: −\$23.2 (*n*=56, −\$0.41/d, **−1.16 bp**), `2022`: −\$23.0 (*n*=41, −\$0.56/d, **−1.57 bp**), `2023`: −\$13.0 (*n*=53, −\$0.25/d, **−0.59 bp**), `2024`: −\$4.9 (*n*=67, −\$0.07/d, **−0.12 bp**), `2025`: −\$147.9 (*n*=74, −\$2.00/d, **−2.66 bp**). **Negative gross in 6/6 years**, but the anomaly's basis-point magnitude varies substantially across years: in 2023 (−0.59 bp) and 2024 (−0.12 bp), the gross drop shrank well below the \$0.30/day (\$0.15/oz all-in RT) avoidance cost.
  - **GMT vs. BST:** `2020–22` GMT −\$47.36 (*n*=68, −\$0.70/d) / BST −\$70.08 (*n*=82, −\$0.86/d); `2023–25` GMT −\$104.66 (*n*=94, −\$1.11/d) / BST −\$61.15 (*n*=100, −\$0.61/d). Consistent across both clock regimes.
  - **Trailing `vol10` regime (gross → net if avoided @ \$0.15/oz):** `<12%`: −\$23.47 (+\$3.4) / −\$41.60 (+\$16.1); `12–16%`: −\$72.57 (+\$57.3) / −\$75.20 (+\$58.4); `≥16%`: −\$21.40 (+\$11.8) / −\$49.02 (+\$33.1). Positive recoverable net in all 6 period × vol cells.
  - **Flat-day comparison:** `v4` held days lost more (−\$0.783 / −\$0.855 per day) than passive 2 oz on `v4`-flat days (−\$0.520 / −\$0.487 per day).
- **PM `14:55–15:05` (`v4` held days):**
  - **By year (gross):** `2020`: −\$5.2, `2021`: +\$24.3, `2022`: +\$23.1, `2023`: −\$42.3, `2024`: −\$22.0, `2025`: −\$46.9. `v4` *made* +\$42.18 in 2020–22 despite flat days dropping −\$0.864/d (trend-conditioned long exposure selectively captures strong afternoon rallies).
  - **GMT vs. BST & vol instability:** `2020–22` GMT +\$52.42 vs. BST −\$10.24; `2023–25` GMT −\$137.92 vs. BST **+\$26.64**, and 100% of 2023–25's gross bleed came from `vol10 < 12%` (−\$132.12), while `12–16%` (+\$15.41) and `≥16%` (+\$5.44) were positive.
- **Why `suppress_entry` has near-zero scope:** `ema_sep` and `nochop` update on 15-minute bars (`:00, :15, :30, :45`), so `v4` initiated **0** new entries inside `10:25–10:35` across all 6 years and only 5 inside `14:55–15:05`.

**Phase 1 gate decision:** Do not stop early — PM alone is clearly unviable in 2020–22, but AM `10:25–10:35` has ~+\$72 / +\$108 recoverable net across all years, GMT/BST, and volatility regimes, warranting a controlled test.

---

## 2. Phase 2 — Preregistered controlled experiment

### Preregistered protocol (fixed before running backtests)
- **Windows & lag alignment:** Executable exposure-free windows `10:25–10:35` (AM) and `14:55–15:05` (PM) `Europe/London`, weekdays only. Under engine `lag=1` on 5m bars, holding 0 oz across `[10:25, 10:35)` (bars closing `10:30` and `10:35`) requires forcing decision bars `10:20` and `10:25` to `0.0` (verified programmatically: `0.0 oz` held on every `10:30` and `10:35` bar close). Applied **after** `v4`'s full gate pipeline (including `shock_exit`) so forced-flat breaks never split a segment before `shock_exit` and accidentally re-enter a shock-exited trade. All other `v4` rules, sizing (2 oz), and costs remain identical.
- **Success criteria (all required to consider holdouts):**
  - **S1:** Beat `v4` on net return and NY 17:00 Sharpe in **both** 2020–22 and 2023–25 at configured costs (\$0.08/oz spread), with worst MDD ≤ 20% and neither period's MDD worse than `v4` by > 0.50pp.
  - **S2:** Remain net-positive vs. `v4` in **both** periods at \$0.15/oz spread (\$0.22/oz RT, ~2× configured).
  - **S3:** Rank in top 5% of open 10-minute 24h London placebo slots on pooled incremental P&L, and exceed the 90th percentile in **both** periods individually.
  - **S4:** Remain net-positive in **both** periods after removing the 5 best incremental days, remain net-positive **excluding 2025** (`2023–24` > 0), and be net-positive in ≥ 4 of 6 years.
  - **S5:** Report paired circular block-bootstrap 95% CIs (5,000 draws, 20 NY days) for both ΔSharpe and ΔPnL.

### Phase 2 results (\$0.08/oz configured spread)

| Variant | 2020–22 Return (MDD), Sharpe [trades] | 2023–25 Return (MDD), Sharpe [trades] | Total | ΔTotal |
|---|---|---|---:|---:|
| **`v4` (baseline)** | +40.43% (−15.64%), 0.65 [461] | +353.81% (−14.68%), 2.28 [477] | +394.24% | — |
| **AM `10:25–10:35` force-flat** | **+47.80% (−14.46%), 0.75 [607]** | **+364.66% (−15.36%), 2.31 [668]** | **+412.46%** | **+18.22pp** |
| AM `10:25–10:35` force-flat (ex-UK hol) | +47.72% (−14.48%), 0.75 [601] | +364.86% (−15.36%), 2.31 [662] | +412.58% | +18.34pp |
| PM `14:55–15:05` force-flat | +31.45% (−16.95%), 0.54 [620] | +359.42% (−14.47%), 2.35 [661] | +390.86% | −3.38pp |
| Both AM+PM force-flat | +38.81% (−15.85%), 0.64 [766] | +370.27% (−14.61%), 2.38 [852] | +409.08% | +14.84pp |
| AM `10:25–10:35` suppress-entry | +40.43% (−15.64%), 0.65 [461] | +353.81% (−14.68%), 2.28 [477] | +394.24% | +0.00pp |
| PM `14:55–15:05` suppress-entry | +39.99% (−15.69%), 0.64 [461] | +355.23% (−14.68%), 2.30 [477] | +395.22% | +0.98pp |
| Both AM+PM suppress-entry | +39.99% (−15.69%), 0.64 [461] | +355.23% (−14.68%), 2.30 [477] | +395.22% | +0.98pp |

- **PM force-flat, Both force-flat, and all suppress-entry variants fail S1 immediately.**
- **AM `10:25–10:35` force-flat** improves return and Sharpe in both periods (+7.36pp / +0.104 SR in 2020–22; +10.85pp / +0.027 SR in 2023–25), **but fails S1's MDD constraint** in 2023–25: max drawdown deepens by **0.68pp** (−14.68% → −15.36%), driven by −\$9.60 of incremental loss during `v4`'s 2023-03-23 → 2023-10-06 drawdown.

---

## 3. Phase 3 — Robustness & falsification (`AM 10:25–10:35` force-flat)

### 3.1 Matched 24-hour placebo (139 open 10-minute London slots)

Forcing `v4` flat across every 10-minute London slot (`00:05–00:15` .. `23:55–00:05`, filtering to 139 liquid slots with ≥ 50 incremental trades):
- **Distribution across 139 slots:** median ΔTotal = **−14.35pp** (typical 10-min avoidance pays ~10pp friction plus missed long drift); 95th percentile ΔTotal = **−0.65pp** (only 6 of 139 slots are net-positive); 90th percentile = −1.41pp (2020–22) and +0.77pp (2023–25).
- **AM `10:25–10:35`:** **Rank #1 / 139** pooled (**+18.22pp**, 99.3rd pct — 4.4× the #2 slot `06:35–06:45` at +4.09pp), **#1 / 139** in 2020–22 (+7.36pp, 99.3rd pct), and **#2 / 139** in 2023–25 (+10.85pp, 98.6th pct). Only two of 139 slots are positive in both periods (`10:25–10:35` at +7.36/+10.85pp and `19:05–19:15` at +1.28/+0.66pp). **Passes S3 decisively.**
- **PM `14:55–15:05`:** Rank **113 / 139** in 2020–22 (−8.99pp, 18.7th pct), #3 / 139 in 2023–25 (+5.61pp), #16 / 139 pooled (−3.38pp). **Fails S3.**

### 3.2 Paired block bootstrap, annual contribution, concentration & turnover

Paired circular block bootstrap (5,000 draws, 20 NY trading days, `AM 10:25–10:35` − `v4`):

| Period | ΔPnL [95% CI], *P*(>0) | ΔSharpe [95% CI], *P*(>0) | Active days (win%, med) | Top-5 days / Ex-top-5 | ΔTrades / ΔTurnover / ΔCosts |
|---|---|---|---|---|---|
| **2020–22** | **+\$73.64** `[+$9.2, +$143.8]`, 0.988 | **+0.104** `[+0.026, +0.188]`, 0.996 | 150 (54.7%, +\$0.21) | +\$39.21 / **+\$34.43** | +146 / +5.84 lots / +\$43.80 |
| **2023–25** | **+\$108.52** `[−$8.1, +$236.9]`, 0.965 | **+0.027** `[−0.035, +0.092]`, 0.805 | 194 (54.1%, +\$0.24) | +\$50.71 / **+\$57.80** | +191 / +7.64 lots / +\$57.30 |

Incremental net P&L by calendar year (`AM 10:25–10:35` − `v4`, total **+\$182.15**):

| 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2025 share | 2023–24 (ex-2025) | 2020–24 (ex-2025) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| +\$55.64 | +\$7.33 | +\$10.66 | **−\$2.57** | **−\$14.88** | +\$125.97 | **69.2%** | **−\$17.45** | +\$56.18 |

- **Concentration & S4 verdict:** Unlike `v5`, AM avoidance **survives removing the 5 best incremental days** in both periods (+\$34.43 and +\$57.80) and is positive in 4/6 years. **However, it fails S4 on ex-2025:** `2023–24` nets **−\$17.45** (2025 supplies 116.1% of 2023–25 and 69.2% of the 6-year gain). Both a much weaker basis-point drop in 2023–24 (−0.59 bp and −0.12 bp vs. −2.66 bp in 2025) and lower nominal gold prices left 2023–24 gross drops below \$0.15/oz all-in RT costs.
- For comparison, **Both AM+PM** fails concentration completely: `2020–22` ex-top-5 is −\$97.76, `2025` share is **101.4%** (2020–24 ex-2025 = −\$2.05), and turnover rises by +680 trades (+27.2 lots, +\$204.00 costs).

### 3.3 Spread & slippage stress (`AM 10:25–10:35` force-flat vs. `v4`)

| Spread/oz (RT cost/oz) | 2020–22 ΔPnL (ΔSR, MDD vs `v4`) | 2023–25 ΔPnL (ΔSR, MDD vs `v4`) |
|---|---|---|
| **\$0.08** (\$0.15, cfg) | +7.36pp (+0.104, −14.5% vs −15.6%) | +10.85pp (+0.027, −15.4% vs −14.7%) |
| **\$0.12** (\$0.19, +\$0.02/side) | +6.20pp (+0.089, −15.2% vs −16.2%) | +9.32pp (+0.017, −15.9% vs −15.1%) |
| **\$0.15** (\$0.22, ~2×) | +5.32pp (+0.077, −15.8% vs −17.2%) | +8.18pp (+0.010, −16.3% vs −15.5%) |
| **\$0.20** (\$0.27, +\$0.06/side) | +3.86pp (+0.057, −16.7% vs −18.9%) | +6.27pp (**−0.002**, −17.0% vs −16.0%) |
| **\$0.25** (\$0.32, ~3×) | +2.40pp (+0.037, −18.8% vs −20.6%) | +4.36pp (**−0.014**, −17.8% vs −16.6%) |
| **\$0.35** (\$0.42) | **−0.52pp** (−0.005, −23.4% vs −24.1%) | +0.54pp (**−0.039**, −19.2% vs −17.8%) |

Passes S2 on raw P&L at \$0.15/oz spread (\$0.22/oz all-in RT: +5.32pp / +8.18pp), **but 2023–25 Sharpe turns negative (−0.002) at \$0.20/oz spread (\$0.27/oz all-in RT)** — i.e., an extra **\$0.06/oz per side** (\$0.12/oz RT) on incremental fills above the configured \$0.08/oz spread (\$0.15/oz all-in RT) eliminates the 2023–25 Sharpe advantage. Archived `ICMarketsEU-Demo` ticks average \$0.086/oz spread overall, with live Raw Spread slippage still unmeasured.

### 3.4 Nearby boundaries (sensitivity only, no retrospective selection), variable duration & UK bank holidays

| Window (`Europe/London`) | 2020–22 ΔPnL (ΔSR, MDD) | 2023–25 ΔPnL (ΔSR, MDD) | ΔTotal |
|---|---|---|---:|
| AM `10:25–10:30` (1b) | +2.84pp (+0.040, −14.97%) | +4.52pp (+0.014, −14.77%) | +7.37pp |
| **AM `10:25–10:35` (2b, prereg)** | **+7.36pp (+0.104, −14.46%)** | **+10.85pp (+0.027, −15.36%)** | **+18.22pp** |
| AM `10:20–10:35` (3b) | +4.21pp (+0.067, −15.11%) | +12.11pp (+0.033, −14.79%) | +16.32pp |
| AM `10:15–10:35` (4b) | +3.34pp (+0.057, −15.60%) | +17.15pp (+0.057, −14.89%) | +20.50pp |
| AM `10:25–10:40` (3b, var. dur.) | +0.73pp (+0.012, −15.09%) | +11.93pp (+0.057, −14.91%) | +12.66pp |
| AM `10:30–10:35` (1b, post-bell) | +0.08pp (+0.005, −15.65%) | +0.54pp (−0.024, −15.67%) | +0.62pp |
| AM `10:30–10:40` (2b, post-bell) | −6.55pp (−0.088, −17.40%) | +1.62pp (+0.006, −15.22%) | −4.94pp |
| PM `14:55–15:00` (1b) | +0.31pp (+0.003, −16.57%) | +3.12pp (−0.024, −15.97%) | +3.43pp |
| **PM `14:55–15:05` (2b, prereg)** | **−8.99pp (−0.114, −16.95%)** | **+5.61pp (+0.068, −14.47%)** | **−3.38pp** |
| PM `14:50–15:05` / `14:55–15:10` | −7.74pp / −8.45pp | −10.99pp / −10.98pp | −18.74pp / −19.43pp |

- **Variable auction duration:** Every AM window spanning the `10:30` bell (`10:25–10:30`, `10:25–10:35`, `10:20–10:35`, `10:15–10:35`, and extended `10:25–10:40`) is positive in both periods, confirming the pressure centers on the 10:30 auction rather than a single lucky bar; extending to `10:40` for longer ICE auction rounds gives back most of 2020–22's edge (+0.73pp) as post-auction drift resumes. Every PM window wider than `14:55–15:00` loses in 2020–22 or both periods.
- **UK bank holidays (LBMA closed while spot XAUUSD trades):** Only **13 active days** across 2020–25 (6 in 2020–22, 7 in 2023–25). Avoiding them netted −\$1.23 (+0.76 / −1.99); excluding UK bank holidays changes total return by only +0.12pp (+412.58% vs. +412.46%). Directionally consistent with an LBMA-auction cause, but too few observations to be decisive.

---

## 4. Scorecard & recommendation

| Criterion | Result (`AM 10:25–10:35` force-flat) | Status |
|---|---|---|
| **S1:** Net + Sharpe up in both periods; MDD ≤ 20% & ≤ 0.5pp worse | +7.36pp/+10.85pp; +0.104/+0.027 SR; **2023–25 MDD −0.68pp worse (−15.36% vs −14.68%)** | **Fail** |
| **S2:** Net-positive in both periods at \$0.15/oz spread | +5.32pp / +8.18pp (but 2023–25 ΔSR turns −0.002 at \$0.20/oz) | **Pass (fragile)** |
| **S3:** Top 5% pooled & >90th pct both periods on 24h 10-min placebo | **#1/139** pooled (99.3rd), **#1/139** (2020–22), **#2/139** (2023–25) | **Pass** |
| **S4:** Ex-top-5 > 0 both periods; ≥4/6 yrs > 0; **2023–24 ex-2025 > 0** | Ex-top-5 +\$34.43/+\$57.80; 4/6 yrs > 0; **2023–24 ex-2025 = −\$17.45** | **Fail** |
| **S5:** Paired bootstrap 95% CIs | 2020–22 excludes zero; **2023–25 crosses zero** (ΔSR `[−0.035, +0.092]`) | **Mixed** |

**Pre-holdout tuning recommendation:** Keep `v4` unchanged and do not spend holdouts based on 2020–25 alone.

---

## 5. Holdout evaluation (2019 & 2026, run frozen at user request)

Run once after the tuning decision, with zero parameter changes, on identical data through `2026-12-18` (\$0.08/oz spread, NY 17:00 Sharpe):

| Variant | 2019 Return (MDD), Sharpe [trades] | 2026 (to 18 Dec) Return (MDD), Sharpe [trades] |
|---|---|---|
| **`v4` (baseline)** | −4.63% (−20.92%), −0.23 [154] | +149.32% (−18.27%), +2.17 [126] |
| **AM `10:25–10:35` force-flat** | −5.29% (−21.12%), −0.27 [203] | **+168.66% (−18.56%), +2.31 [175]** |
| PM `14:55–15:05` force-flat | −1.51% (−20.92%), −0.02 [202] | +140.28% (−19.64%), +2.08 [164] |
| Both AM+PM force-flat | −2.17% (−21.23%), −0.07 [251] | +159.63% (−19.68%), +2.23 [213] |

### Detailed diagnostics (`AM 10:25–10:35` force-flat vs. `v4`)

- **`2019` (gold ~\$1,300–\$1,500/oz):**
  - `v4` gross P&L inside `10:25–10:35`: **−\$8.13** across 49 active days (−\$0.17/d) vs. \$14.70 extra round-trip costs → net **−\$6.57** (−0.66pp; 49.0% win, median −\$0.08; ex-top-5 −\$15.84).
  - Paired bootstrap (5,000 draws, 20 NY days): ΔPnL = −\$6.57 `[−\$18.5, +\$5.6]` (*P* = 0.137); ΔSharpe = −0.044 `[−0.141, +0.033]` (*P* = 0.140).
  - Spread stress (`2019` ΔPnL / ΔSR): \$0.08 → −0.66pp (−0.044); \$0.15 → −1.34pp (−0.089); \$0.20 → −1.83pp (−0.120); \$0.25 → −2.32pp (−0.152).
- **`2026` to 18 Dec (gold ~\$4,000+/oz):**
  - `v4` gross P&L inside `10:25–10:35`: **−\$208.14** across 49 active days (−\$4.25/d) vs. \$14.70 extra round-trip costs → net **+\$193.44** (**+19.34pp**; **77.6% win rate** [38/49 days], median **+\$3.88/d**, top-5 +\$110.44, **ex-top-5 +\$83.00**).
  - Monthly ΔPnL (positive in **9 of 11 active months**): Jan +\$26.8, Feb +\$9.5, Mar +\$48.6, Apr +\$42.4, May −\$33.5, Jul +\$27.9, Aug +\$43.2, Sep +\$1.8, Oct +\$21.3, Nov +\$8.1, Dec −\$2.6.
  - Paired bootstrap: **ΔPnL = +\$193.44 `[+\$39.7, +\$354.4]`** (*P* = 0.994); **ΔSharpe = +0.138 `[+0.018, +0.307]`** (*P* = 0.988) — both 95% CIs exclude zero on the frozen 2026 evaluation (now spent).
  - Spread stress (`2026` ΔPnL / ΔSR): \$0.08 spread (\$0.15 RT) → +19.34pp (+0.138); \$0.15 (\$0.22 RT) → +18.66pp (+0.134); \$0.20 (\$0.27 RT) → +18.17pp (+0.130); **\$0.25 (\$0.32 RT) → +17.68pp (+0.127)** (MDD −18.79% vs. `v4`'s −18.46%).
  - **Broker feed consistency check (`ICMarketsEU-Demo`, Apr 22 – Dec 18 2026, 47,480 shared 5m bars):** `v6` returns **+22.92%** (Sharpe **0.809**, MDD −29.61%, 93 trades) vs. `v4`'s **+16.49%** (Sharpe **0.669**, MDD −29.46%, 67 trades) — +6.43pp / +0.140 Sharpe higher, agreeing within +0.08pp of Dukascopy (+22.84%, Sharpe 0.806, 99.94% position agreement). This confirms broker-feed consistency across the same 2026 market events rather than an independent calendar sample.

### Economic interpretation across all 8 years (2019–2026)

`v4` lost money **gross** inside AM `10:25–10:35` in **8 out of 8 consecutive years** (2019 −\$8.1, 2020 −\$71.2, 2021 −\$23.2, 2022 −\$23.0, 2023 −\$13.0, 2024 −\$4.9, 2025 −\$147.9, 2026 −\$208.1), consistent with Nilsson's (2015) documented AM London auction downward pressure — unlike `v5`'s post-PM bounce, which failed 2026 by −54.9pp.

Two separate forces drive the divergence between `2019`/`2023`/`2024` (small net losses of −\$2.6 to −\$14.9/yr) and `2020`/`2025`/`2026` (large net gains):
1. **Substantial variation in the anomaly's basis-point magnitude itself:** across 2020–25, average gross AM-window returns on `v4`-held days were **−3.52, −1.16, −1.57, −0.59, −0.12, and −2.66 bp** respectively — meaning 2023 and 2024 were far weaker *in percentage terms*, not merely lower-priced.
2. **Nominal price scaling against fixed-dollar friction:** IC Markets' \$0.15/oz all-in round-trip cost (\$0.08 spread + \$0.07 commission) is fixed in dollars while a basis-point drop scales with gold's nominal price. At \$1,400–\$2,400 gold, a 1 bp drop (\$0.14–\$0.24/oz) barely covers \$0.15/oz all-in RT costs; at \$3,500–\$5,000 gold, a 1 bp drop (\$0.35–\$0.50/oz) covers \$0.15/oz all-in RT costs by roughly **2.3–3.3×** (and larger multi-bp years like 2025–26 clear it easily).

Live fill quality at `10:25` and `10:35` London on IC Markets Raw Spread remains the main unmeasured risk: an extra \$0.06/oz per side (\$0.20/oz effective spread / \$0.27/oz all-in RT) eliminates the 2023–25 Sharpe advantage, so live execution friction should be monitored against that threshold.

---

## 6. Reproduction

### CLI (tuning & holdout verification)

```bash
# Tuning periods only (2020-22 and 2023-25)
quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v6.yaml --format text

# Holdouts (2019 & 2026)
quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v6.yaml --with-holdout 2019 2026 --format text
```

### Python reproduction (Phase 1–3 attribution, variants, spread stress & 144-slot 24h placebo)

Save as `repro_v6_auction_avoidance.py` and run from the repo root (`python repro_v6_auction_avoidance.py`; tuning 2020–25 only, no holdouts):

```python
import datetime as dt
from dataclasses import replace
from pathlib import Path
import numpy as np, pandas as pd, yaml
from quantlab.engine.backtest import backtest_positions_account_margin
from quantlab.engine.metrics import daily_returns_from_equity, max_drawdown_percent, sharpe, sharpe_from_returns
from quantlab.engine.swap import load_fed_funds, long_swap_per_oz
from quantlab.paths import FED_FUNDS
from quantlab.pipeline import backtest_config, decision_allow_mask, prepare_periods
from quantlab.strategies import TrendStrategyWithGates

PERIODS = [("2020-2022", dt.date(2020, 1, 1), dt.date(2022, 12, 31)),
           ("2023-2025", dt.date(2023, 1, 1), dt.date(2025, 12, 31))]
# Always load the frozen v4 stamp as baseline (current.yaml is now v6).
cfg = yaml.safe_load(Path("src/quantlab/configs/research/trend_based_gates_v4.yaml").read_text())
prep, bc, rates = prepare_periods(cfg, periods=PERIODS), backtest_config(cfg), load_fed_funds(FED_FUNDS)

def block_mask(t_lon, wins, lag=1):
    mins, wd = t_lon.hour * 60 + t_lon.minute, t_lon.dayofweek < 5
    blk = np.zeros(len(t_lon), dtype=bool)
    for es, ee in wins:
        ds, de = (es - 5 * lag) % 1440, (ee - 5 * lag) % 1440
        blk |= ((mins >= ds) & (mins < de)) if ds < de else ((mins >= ds) | (mins < de))
    return blk & wd

def apply_mode(pos, blk, mode):
    p = pos.to_numpy(dtype=float).copy()
    if mode == "force_flat":
        p[blk] = 0.0
    else:
        in_p = False
        for i in range(len(p)):
            if blk[i] and not in_p and p[i] > 0: p[i] = 0.0
            in_p = p[i] > 0
    return pd.Series(p, index=pos.index, dtype=float)

def run_bt(px, pos, c, sw):
    return backtest_positions_account_margin(
        prices=px, positions_size=pos, initial_capital=c.initial_capital, leverage=c.leverage,
        lot_per_size=c.lot_per_size, contract_size_per_lot=c.contract_size_per_lot,
        fee_per_lot=c.fee_per_lot, spread_per_lot=c.spread_per_lot, lag=c.lag,
        max_size=c.max_size, margin_policy=c.margin_policy, swap_per_unit=sw,
    )

def paired_boot(eq0, eq1, n_boot=5000, block=20, seed=42):
    r0, r1 = daily_returns_from_equity(eq0), daily_returns_from_equity(eq1)
    idx_c = r0.index.intersection(r1.index)
    a, b = r0.loc[idx_c].to_numpy(), r1.loc[idx_c].to_numpy()
    ny = lambda eq: eq.groupby(((eq.index - pd.Timedelta(1, "ns")).tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).normalize()).last()
    c0, c1 = ny(eq0), ny(eq1)
    dd = (c1.diff().fillna(c1.iloc[0] - 1000.0) - c0.diff().fillna(c0.iloc[0] - 1000.0)).to_numpy()
    rng, n, m = np.random.default_rng(seed), len(a), len(dd)
    nb, nb_d = int(np.ceil(n / block)), int(np.ceil(m / block))
    dsr, dpnl = np.empty(n_boot), np.empty(n_boot)
    for i in range(n_boot):
        ix = np.concatenate([np.arange(s, s + block) % n for s in rng.integers(0, n, nb)])[:n]
        dsr[i] = sharpe_from_returns(b[ix]) - sharpe_from_returns(a[ix])
        idxd = np.concatenate([np.arange(s, s + block) % m for s in rng.integers(0, m, nb_d)])[:m]
        dpnl[i] = dd[idxd].sum()
    return (sharpe_from_returns(b) - sharpe_from_returns(a), *np.percentile(dsr, [2.5, 97.5]), (dsr > 0).mean(),
            dd.sum(), *np.percentile(dpnl, [2.5, 97.5]), (dpnl > 0).mean())

# Prepare v4 base decisions & backtests
v4_dec, px_ev, sw_ev, tlon, v4_bt = {}, {}, {}, {}, {}
for p in prep:
    px_ev[p.name] = p.prices[p.prices.index >= pd.Timestamp(p.start, tz="UTC")]
    sw_ev[p.name] = long_swap_per_oz(px_ev[p.name].dropna(), over_fed_funds=bc.swap_long_over_fed_funds, rates=rates)
    tlon[p.name] = p.prices.index.tz_convert("Europe/London")
    mask = decision_allow_mask(pd.DatetimeIndex(p.prices.index), p.load_start or p.start, p.end, cfg=cfg, lag=bc.lag)
    v4_dec[p.name] = TrendStrategyWithGates.from_config(cfg, allow_mask=mask).generate_positions(p.prices, context={**p.context, "allow_mask": mask})
    v4_bt[p.name] = run_bt(px_ev[p.name], v4_dec[p.name], bc, sw_ev[p.name])

# 1) Phase 1 yearly AM 10:25-10:35 gross attribution (dollars & bp on v4-held days)
for p in prep:
    bt, px = v4_bt[p.name], px_ev[p.name]
    held, t_ev = bt["contract_units"].shift(1).fillna(0.0), bt.index.tz_convert("Europe/London")
    m = ((t_ev.hour * 60 + t_ev.minute).isin([630, 635])) & (t_ev.dayofweek < 5)
    df = pd.DataFrame({"date": t_ev.date, "year": t_ev.year, "held": held.to_numpy(),
                       "gross": (held * px.diff()).to_numpy(), "p0": px.shift(1).to_numpy()})[m]
    for y, g in df.groupby("year"):
        hd = g.groupby("date").agg(hmax=("held", "max"), gross=("gross", "sum"), p0=("p0", "first"))
        hd = hd[hd["hmax"] > 0]
        print(f"AM gross {y}: n={len(hd)}, gross=${hd['gross'].sum():+.2f}, avg_bp={((hd['gross']/2.0)/hd['p0']*1e4).mean():+.2f}")

# 2) Phase 2 variants (AM 10:25-10:35, PM 14:55-15:05, Both; force_flat vs suppress_entry)
AM, PM = [(625, 635)], [(895, 905)]
am_bts = {}
for name, wins, mode in [("AM force_flat", AM, "force_flat"), ("PM force_flat", PM, "force_flat"),
                         ("Both force_flat", AM + PM, "force_flat"), ("AM suppress", AM, "suppress_entry"),
                         ("PM suppress", PM, "suppress_entry")]:
    res = {}
    for p in prep:
        bt = run_bt(px_ev[p.name], apply_mode(v4_dec[p.name], block_mask(tlon[p.name], wins, bc.lag), mode), bc, sw_ev[p.name])
        res[p.name] = ((bt["equity"].iloc[-1] / 1000 - 1) * 100, max_drawdown_percent(bt["equity"]), sharpe(bt["equity"]), bt)
    if name == "AM force_flat": am_bts = {k: v[3] for k, v in res.items()}
    print(f"{name:<16} | 20-22 {res['2020-2022'][0]:+6.2f}% ({res['2020-2022'][1]:+6.2f}%) {res['2020-2022'][2]:.2f} | "
          f"23-25 {res['2023-2025'][0]:+6.2f}% ({res['2023-2025'][1]:+6.2f}%) {res['2023-2025'][2]:.2f}")

# 3) AM force_flat: yearly net delta, ex-top-5 concentration, paired block bootstrap, and spread stress
yrs = {}
for p in prep:
    d = am_bts[p.name]["pnl"] - v4_bt[p.name]["pnl"]
    nz = d.groupby(d.index.normalize()).sum(); nz = nz[nz.abs() > 1e-9]
    dsr, sr_lo, sr_hi, sr_p, dp, p_lo, p_hi, p_p = paired_boot(v4_bt[p.name]["equity"], am_bts[p.name]["equity"])
    print(f"{p.name}: dPnL=${dp:+.2f} [{p_lo:+.1f},{p_hi:+.1f}] P={p_p:.3f} | dSR={dsr:+.3f} [{sr_lo:+.3f},{sr_hi:+.3f}] P={sr_p:.3f} | ex_top5=${d.sum()-nz.nlargest(5).sum():+.2f}")
    for y, g in d.groupby(d.index.year): yrs[int(y)] = round(float(g.sum()), 2)
print("Yearly net delta:", yrs, f"| 2023-24 ex-2025=${yrs[2023]+yrs[2024]:+.2f} | 2025 share={yrs[2025]/sum(yrs.values())*100:.1f}%")

for sp in (0.08, 0.15, 0.20, 0.25):
    c_sp = replace(bc, spread_per_lot=sp * 50.0)
    line = []
    for p in prep:
        b0 = run_bt(px_ev[p.name], v4_dec[p.name], c_sp, sw_ev[p.name])
        b1 = run_bt(px_ev[p.name], apply_mode(v4_dec[p.name], block_mask(tlon[p.name], AM, bc.lag), "force_flat"), c_sp, sw_ev[p.name])
        line.append(f"{p.name} dPnL={(b1['equity'].iloc[-1]-b0['equity'].iloc[-1])/10:+.2f}pp dSR={sharpe(b1['equity'])-sharpe(b0['equity']):+.3f}")
    print(f"spread=${sp:.2f}/oz (RT ${sp+0.07:.2f}) | " + " | ".join(line))

# 4) 144-slot 24h London 10-min placebo (filters to liquid slots with >= 50 extra trades)
rows = []
for sm in range(5, 1445, 10):
    wins = [(sm % 1440, (sm + 10) % 1440)]
    d, dtr = {}, 0
    for p in prep:
        pos = apply_mode(v4_dec[p.name], block_mask(tlon[p.name], wins, bc.lag), "force_flat")
        bt = run_bt(px_ev[p.name], pos, bc, sw_ev[p.name])
        d[p.name] = (bt["equity"].iloc[-1] - v4_bt[p.name]["equity"].iloc[-1]) / 10.0
        in0, in1 = v4_bt[p.name]["position"] > 0, bt["position"] > 0
        dtr += int((in1 & ~in1.shift(1, fill_value=False)).sum()) - int((in0 & ~in0.shift(1, fill_value=False)).sum())
    rows.append((f"{sm%1440//60:02d}:{sm%1440%60:02d}-{(sm+10)%1440//60:02d}:{(sm+10)%1440%60:02d}", d["2020-2022"], d["2023-2025"], d["2020-2022"]+d["2023-2025"], dtr))
dfp = pd.DataFrame(rows, columns=["slot", "d1", "d2", "dtot", "dtr"])
dfp = dfp[dfp["dtr"] >= 50].sort_values("dtot", ascending=False).reset_index(drop=True)
print("Top 5 / 139 open 10m slots:\n", dfp.head(5).to_string(index=False))
```
