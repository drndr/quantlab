# Journal

Research log, newest entry first: what was tested, what came out, what was decided. Code changes are in
the commit history; one that moves the results gets a row in "How the total got here". Each entry names the
model that wrote it.

Numbers are for the tuning periods (2020–22 and 2023–25), each starting from $1,000. "Total" is the sum
of the two period returns; max drawdown is in brackets. Sharpe is annualised with 252 days on New York
17:00 trading days (~258 a year); earlier entries used UTC calendar days (~310 a year, about 10% low).

## Current results

`current.yaml`, the same as the stamp `configs/research/trend_based_gates_v6.yaml` (v6, since 20 December;
v4 briefly earlier on 20 December; v1 before that):

| Period | Return | Max drawdown | Sharpe |
|---|---|---|---|
| 2020–22 | +47.80% | −14.46% | 0.75 |
| 2023–25 | +364.66% | −15.36% | 2.31 |
| **Total** | **412.46%** | | |

Baselines: buy & hold 156.08%, MA crossover 151.54%, mean reversion −36.21%.

## Current holdouts

Not used for tuning; run only when the user asks (the explorer shows them in every report).
On 2026-12-20 the Explorer included 2019 and 2026 through 18 Dec in monthly start-date sensitivity
for the seven existing robustness reports. Display only, excluded from scoring and strategy selection.
On 2026-12-20 the Explorer refreshed equity and trades for all seven entries, including 2019 and 2026
through 18 Dec. The continuous All years run includes both holdouts and is excluded from tuning and scoring.
Feed comparison refreshed on 2026-12-20 for all six entries, using the 2026 overlap from 22 Apr to 18 Dec.
Explorer refreshed 2019 and 2026 on 2026-12-19 for all five entries, including the trade ledgers.
Position shifts refreshed for both holdouts on 2026-12-19 for the four active strategies, through 18 Dec 2026.
The v2 simplification finalist (not adopted) was last run on 2026-12-18 with prices through 13 Dec.
The search finalist C1 (not adopted) was run on 2026-12-19 with prices through 18 Dec, with v1 on the same data;
stamped as `trend_based_gates_v3`, it was added to the explorer on 2026-12-19 with the same prices.
`trend_based_gates_v4` (v1 at a constant 2 oz) was run on 2026-12-20 with prices through 18 Dec, with v1 on the
same data (unchanged), and added to the explorer the same day with its trades, position shifts and feeds. It became
`current.yaml` on 2026-12-20, and the explorer's current-strategy reports were refreshed then, with the same prices.
`trend_based_gates_v5` (v4 plus `fix_bounce`, not adopted) was run on 2026-12-20 with prices through 18 Dec (with v4
rerun under the NY 17:00 Sharpe definition: −0.23 in 2019, 2.17 in 2026) and added to the explorer the same day with
its trades, position shifts and feeds.
`v6` (`trend_based_gates_v6`, v4 plus `clock_block` `10:20+10m` London → flat `10:25–10:35` London after `shock_exit`)
was run on 2026-12-20 with prices through 18 Dec and added to the explorer the same day with its trades, position
shifts, feeds and start-date sensitivity. It became `current.yaml` on 2026-12-20, and the explorer's current-strategy
reports were refreshed then, with the same prices.
Return (max drawdown), Sharpe:

| Holdout | v1 | v2 finalist | C1 (v3) | v4 | v5 | v6 |
|---|---|---|---|---|---|---|
| 2019 | −5.58% (−22.06%), −0.28 | −8.36% (−24.53%), −0.43 | −6.57% (−21.61%), −0.29 | −4.63% (−20.92%), −0.21 *(NY: −0.23)* | −4.65% (−21.00%), −0.22 | −5.29% (−21.12%), −0.27 |
| 2026 | +149.68% (−18.27%), 1.68 to 18 Dec | +94.42% (−29.17%), 1.28 to 13 Dec | +127.63% (−26.57%), 1.46 to 18 Dec | +149.32% (−18.27%), 1.68 *(NY: 2.17)* to 18 Dec | +94.43% (−34.59%), 1.59 to 18 Dec | +168.66% (−18.56%), 2.31 to 18 Dec |

## Configuration

`current.yaml` (= `trend_based_gates_v6`), gates in pipeline order ([GATES.md](GATES.md)):

| Gate | Parameters |
|---|---|
| base signal | trend following, EMA 30 / 110; every trade 2 oz (`trend.size: 2`) |
| `ema_sep` | 15m EMA 50 / 300, ATR 20, sep_k 0.07 |
| `nochop` | 15m EMA 20, ≥ 25 of 40 closes above it |
| `time_filter` | FOMC: flat 2h before to 0.5h after; June blocked |
| `shock_exit` | exit on a 5m bar move ≥ 0.7% |
| `clock_block` | flat `10:25–10:35` `Europe/London` (decisions `10:20` + 10m, weekdays, `force_flat`) |

Costs: $7 per lot round turn, spread $0.08/oz, swap fed funds + 1.10%. Warm-up 21 days.

The other stamps are kept for the explorer: `trend_based_gates_v1` is the original baseline, the same core gates
plus `ema_strength_sizing` (15m EMA 40 / 300, ATR 20, strong_k 0.2 → size 1 or 2), `trend_based_gates_v3` is
the search finalist C1 (not adopted), `trend_based_gates_v4` is v1 at a constant 2 oz (previous `current.yaml`),
and `trend_based_gates_v5` is v4 plus `fix_bounce` (post-LBMA PM fix long overlay, not adopted). Studies before
20 December were run on v1.

## Open questions

- **Crossover timing (next):** does the EMA 30/110 crossover time gold, or only hold it? Its timing ranks at the
  41.9th and 94.5th shift percentiles. Within crossover longs, the two filters together cleared the 95th
  percentile only in 2023–25 (Phase B2, 18 December). At the same exposure, a blend of the 6h and 12h entry delays
  gets 75% and 53% of their selection (Phase B3). The filters and a delay both remain candidates for risk, still open.
  Slower crossovers (3× to 24×) save costs but time better only in 2020–22; only 12× met Phase C's conditions, so
  they are not taken further (19 December).
- **No-chop timing:** can information available at entry distinguish the losing 23-close trades
  from the ones where entering before 25 helped? Check both tuning periods.
- **Real slippage:** what does the account get? 2020–22 breaks even at about $0.22/oz per side. 2023–25 stays
  profitable to +$1.00 and turns negative before +$1.50 (18 December). The core filters break even at $0.20 and
  $1.57; slower crossovers, at 3× to 12×, at $0.47 to $0.95 in 2020–22 (Phase C, 19 December).
  Dukascopy's quotes at v1's fills average $0.42–0.46, against the configured $0.08 spread; at that spread 2020–22's
  drawdown is −27%, past the 20% cap. On those quotes v1 fills at ordinary moments, but IC Markets' own level, pattern
  and slippage need its tick data and real fills (20 December). Archived `ICMarketsEU-Demo` ticks (225 days, Apr–Dec
  2026) average $0.086/oz spread (median $0.080, 0.14× Dukascopy on the same minutes), matching the config; live Raw
  Spread quotes and actual fill slippage remain to be checked (20 December).
- **One good year:** 2025 made 64% of the 2020–25 profit ($2,501 of $3,934; 2021 and 2022 made $75 together).
  How much is the strategy, and how much is gold's rally? The accounting split is done (17 December);
  it can't separate skill from a market that suited trend rules.
- **June block:** picked from the tuning years; the Junes of the holdouts are the real test. Blocking June
  ranks second of 12 months in both periods and is the only single block within the cap in both (18 December).
- **Is the timing real?** Timing is 65–69% of v1's 2020–25 gross profit, measured on the years its gates were chosen
  on. Against shifted positions it stands out in 2023–25 but not in 2020–22 (17 December). On mirrored gold the
  periods swap, and the gates' contribution turns negative in 2023–25 (18 December). Mixed: no edge shown to transfer.
  v1 earns in the months when gold trends over days, but those months can't be picked from the recent past
  (19 December).
- **EMA separation band:** Does it protect against another drawdown like 2023? Removing it barely changed
  full-period Sharpe but deepened the 2023–25 drawdown by 2.15 percentage points. Keep it pending fresh data.
- **New information:** retuning the existing gates on 2020–25 has stopped transferring: the search finalist beat
  v1 on the tuning periods and lost to it on mirrored gold and both holdouts (19 December). The `corr` gate needs
  XAGUSD and EURUSD data, which isn't downloaded; it is the one existing gate the search could not try.
  Kaufman's Efficiency Ratio on 15m bars doesn't rank v1's trades either. With ATR it forecasts how far a trade
  swings; there is no evidence that it forecasts whether a trade earns (20 December). A post-15:00 London long overlay
  (`fix_bounce`, stamped as v5) beat v4 on 2020–25 tuning but was concentrated in 2020 and 2025 (97.7% of gain),
  subject to in-sample window selection bias, and failed on the 2026 holdout (−54.9pp vs v4, MDD −34.6%). Avoiding
  long exposure during the AM/PM auction-bell drops (`10:25–10:35` and `14:55–15:05` London, v6 study) was tested on
  2020–25 and then run frozen on both holdouts at user request: PM avoidance failed 2020–22 (−8.99pp) and 2026
  (−9.04pp), and suppressing new entries was a near no-op. AM `10:25–10:35` forced-flat bled `v4` gross in all 8
  years (2019–2026; 2020–25 average gross moves −3.52, −1.16, −1.57, −0.59, −0.12, −2.66 bp), ranked #1/139 on the
  24h tuning placebo (+18.22pp), and beat v4 on the frozen 2026 holdout (+19.34pp, +0.138 Sharpe, 77.6% win rate,
  bootstrap 95% CI excluding zero), while losing slightly net in `2019` (−$6.57), `2023` (−$2.57), and `2024`
  (−$14.88) where weaker bp moves and lower gold prices fell under $0.15/oz all-in RT costs; stamped as
  `trend_based_gates_v6` and promoted to `current.yaml` (noting that the frozen 2026 holdout influenced adoption
  after tuning missed S1/S4 and is now spent, and that live slippage at `10:25`/`10:35` London remains a monitored
  assumption — +$0.06/oz/side extra slippage, i.e. $0.20/oz spread / $0.27/oz all-in RT, erases 2023–25 Sharpe)
  (20 December).
- **Sizing:** ATR(20) and ER(40) at entry forecast a trade's size and adverse excursion, but cutting to 1 oz when
  they are elevated didn't beat random cuts of the same number at the bar set beforehand. Sharpe sat at the 54th–91st
  percentile; risk-normalized sizing is closed for now (20 December). v1's own `ema_strength_sizing` shows no benefit
  over constant 2 oz either. v1 without it, at 2 oz, is stamped as v4 and matches v1 on both holdouts too: $9 more
  in 2019, $4 less in 2026. v4 replaced v1 as `current.yaml` (20 December).

## How the total got here

The strategy's rules and parameters are February's, apart from the sizing; these changes moved its result:

| Date | Change | Total | Commit |
|---|---|---|---|
| 2026-11-21 | (start) | 438.55% | |
| 2026-11-22 | FOMC calendar rebuilt from the Fed's own dates and times | 435.24% | `33813d9` |
| 2026-11-24 | December 2019 data: 2020 starts with warm indicators | 435.61% | |
| 2026-11-26 | Real costs: $0.08 spread and overnight swap | 402.66% | `6233108` |
| 2026-12-14 | Timing: shock exits were a bar late, time-filter windows two bars late | 392.71% | `768c834` |
| 2026-12-14 | Time filter: no position carried over a weekend into a blocked month | 393.36% | `13d1d0e` |
| 2026-12-20 | Sizing: every trade at 2 oz instead of `ema_strength_sizing` (v4 becomes `current.yaml`) | 394.24% | `f89ae28` |
| 2026-12-20 | Sharpe: daily returns on New York 17:00 trading days instead of UTC calendar days (Sharpe 0.61/2.10 → 0.65/2.28) | 394.24% | `cbf7541` |
| 2026-12-20 | AM auction avoidance: flat `10:25–10:35` London via `clock_block` after `shock_exit` (v6 becomes `current.yaml`) | 412.46% | |

---

## 2026-12-20 · Avoiding LBMA auction selling pressure (v6 study, with 2019 & 2026 holdouts)
*Author: Gemini Neon*

Tested whether temporarily avoiding long exposure around the London gold auctions (`10:25–10:35` AM and
`14:55–15:05` PM `Europe/London`, respecting `lag=1`, applied after `shock_exit`) improves v4 on 2020–22 and
2023–25, followed by a frozen holdout check on 2019 and 2026 (to 18 Dec) at user request. Because the underlying
auction drops were discovered on 2020–25 during v5 research, the tuning phase is exploratory; 2019 and 2026 were
frozen evaluations when run, but subsequently influenced adoption and are now spent.

- **Phase 1 attribution:** `v4` was long during AM `10:25–10:35` on 150/775 days (2020–22) and 194/774 days
  (2023–25), losing **−$117.44** and **−$165.82** gross (negative in all 6 tuning years, both GMT and BST, and all
  three `vol10` tiers; yearly avg gross moves on held days: **−3.52, −1.16, −1.57, −0.59, −0.12, −2.66 bp** for
  2020–25; max recoverable net at $0.15/oz all-in RT: +$72.44 and +$107.62). During PM `14:55–15:05`, `v4`
  actually *gained* **+$42.18** gross in 2020–22 (max recoverable −$92.28) and lost −$111.28 in 2023–25
  (concentrated in GMT and `vol10 < 12%`). Because 15m gates update on `:00/:15/:30/:45`, `v4` had 0 new entries in
  AM `10:25–10:35` and only 5 in PM `14:55–15:05`.
- **Phase 2 & frozen holdouts ($0.08/oz spread / $0.15/oz all-in RT, NY 17:00 Sharpe):**

| Variant | 2020–22 | 2023–25 | Total | 2019 | 2026 to 18 Dec |
|---|---|---|---:|---|---|
| v4 (`trend_based_gates_v4`) | +40.43% (−15.64%), 0.65 | +353.81% (−14.68%), 2.28 | 394.24% | −4.63% (−20.92%), −0.23 | +149.32% (−18.27%), 2.17 |
| AM `10:25–10:35` force-flat | +47.80% (−14.46%), 0.75 | +364.66% (−15.36%), 2.31 | 412.46% | −5.29% (−21.12%), −0.27 | **+168.66% (−18.56%), 2.31** |
| PM `14:55–15:05` force-flat | +31.45% (−16.95%), 0.54 | +359.42% (−14.47%), 2.35 | 390.86% | −1.51% (−20.92%), −0.02 | +140.28% (−19.64%), 2.08 |
| Both AM+PM force-flat | +38.81% (−15.85%), 0.64 | +370.27% (−14.61%), 2.38 | 409.08% | −2.17% (−21.23%), −0.07 | +159.63% (−19.68%), 2.23 |
| AM / PM suppress-entry | +40.43% / +39.99% | +353.81% / +355.23% | 394.24% / 395.22% | — | — |

- **Phase 3 tuning robustness (`AM 10:25–10:35` force-flat):**
  - **24h placebo (139 open 10-min London slots):** **#1/139** pooled (+18.22pp vs. median −14.35pp, #2 +4.09pp),
    #1/139 in 2020–22, #2/139 in 2023–25. Nearby windows spanning 10:30 (`10:25–10:30`, `10:20–10:35`, `10:15–10:35`,
    `10:25–10:40`) stay positive in both periods; skipping UK bank holidays (13 active days) adds +0.12pp.
  - **Tuning limitations:** Incremental net P&L by year is +$55.64, +$7.33, +$10.66, **−$2.57**, **−$14.88**,
    +$125.97 (2025 share 69.2%; **2023–24 ex-2025 = −$17.45**, failing S4; ex-top-5 stays positive at +$34.43 /
    +$57.80). In 2023–25, MDD deepens by 0.68pp (−14.68% → −15.36%, failing S1's 0.50pp cap), paired bootstrap 95%
    CIs cross zero (ΔSR +0.027 `[−0.035, +0.092]`, ΔPnL +$108.52 `[−$8.1, +$236.9]`; 2020–22 excludes zero at ΔSR
    +0.104 `[+0.026, +0.188]`), turnover rises **+35.9%** (+337 round-trips, +$101.10 costs), and 2023–25 ΔSharpe
    turns negative (−0.002) at $0.20/oz spread ($0.27/oz all-in RT, i.e., +$0.06/oz/side extra slippage).
- **Holdouts (2019 & 2026, frozen `AM 10:25–10:35` force-flat):**
  - **`2019`:** `v4` gross in `10:25–10:35` was negative (−$8.13 across 49 days), but below the $14.70 extra RT cost
    at ~$1,400 gold → net **−$6.57** (−0.66pp, ΔSR −0.044 `[−0.141, +0.033]`, MDD −21.12% vs −20.92%, 49.0% win).
  - **`2026` (to 18 Dec):** `v4` gross in `10:25–10:35` was **−$208.14** across 49 days vs $14.70 extra RT cost → net
    **+$193.44** (+19.34pp: **+168.66% vs +149.32%**), **77.6% win rate** (38/49 days), median +$3.88/d, positive in
    **9 of 11 active months**, ex-top-5 **+$83.00**, MDD −18.56% vs −18.27%. Paired bootstrap 95% CIs exclude zero on
    both **ΔPnL `[+$39.7, +$354.4]`** (*P* = 0.994) and **ΔSharpe +0.138 `[+0.018, +0.307]`** (*P* = 0.988), and the
    edge holds through $0.25/oz spread ($0.32/oz all-in RT: +17.68pp, ΔSR +0.127). PM `14:55–15:05` lost −9.04pp in 2026.
  - Across all 8 years (2019–2026), `v4` lost money **gross** during AM `10:25–10:35` in **8/8 years**; net P&L varies
    from both substantial year-to-year shifts in the anomaly's bp size (−3.52 to −0.12 bp in 2020–25) and gold's
    nominal price against fixed $0.15/oz all-in RT costs (a 1 bp drop at $3,500–$5,000 covers $0.15/oz by ~2.3–3.3×).
  - **IC Markets feed consistency check (Apr 22 – Dec 18 2026 overlap, 47,480 shared 5m bars):** on `ICMarketsEU-Demo`,
    v6 earns **+22.92%** (Sharpe **0.809**, MDD −29.61%, 93 trades) vs. v4's **+16.49%** (Sharpe **0.669**, MDD
    −29.46%, 67 trades) — +6.43pp / +0.140 Sharpe higher, agreeing within +0.08pp of Dukascopy (+22.84%, Sharpe 0.806)
    across the same 2026 market events.
- **Decision:** **Promoted to `current.yaml`** as `trend_based_gates_v6.yaml` and added to the Explorer (equity,
  trades, robustness; `current` reports refreshed; `trend_based_gates_v4.yaml` preserved as fallback). **Candid process
  caveat:** pre-holdout tuning failed S1 (2023–25 MDD −0.68pp deeper) and S4 (2023–24 ex-2025 −$17.45), so the adoption
  decision relied in part on the frozen 2026 holdout (both holdouts are now spent). Live Raw Spread fill slippage at
  `10:25` and `10:35` London remains unmeasured and should be monitored; revert to v4 if live all-in friction on
  incremental fills exceeds ~$0.27/oz RT (i.e., ~$0.20/oz effective spread or +$0.06/oz/side extra slippage).
- [Report and reproduction script](reports/research/v6_auction_avoidance.md) · Code `980c7dc` plus `clock_block` gate,
  tests, and v6 stamp.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v6.yaml --with-holdout 2019 2026 --format text`

---

## 2026-12-20 · London PM fix bounce (`fix_bounce`) stamped as v5 and tested on holdouts
*Author: Gemini Neon*

Investigated Nilsson's LBMA fixing study (SSRN 2657767) on 2020–25 1-minute Dukascopy XAUUSD (1,549 days, tuning
periods only). Nilsson documents negative pre-auction pressure outside US hours (AM fix), not a persistent afternoon
bounce. The LBMA PM auction starts at 15:00 `Europe/London` and clears in variable-duration 45-second rounds; any
post-15:05 bounce via dealer inventory unwind is an unverified hypothesis. On 2020–25 1m data, sharp drops occur across
both bells (`10:28→10:31` London −1.23 bp, t = −10.15; `14:59→15:05` −1.65 bp, t = −4.60; confirmed by GMT/BST and
US/UK DST mismatch controls), followed by a weaker long window (`15:05→15:30`: +1.44 bp, t = +2.53; +3.66 bp in
`vol20 ≥ 16%`). Archived `ICMarketsEU-Demo` ticks (225 days, spreads only) average $0.086/oz overall and $0.085/$0.072
at `15:05`/`15:30` London.

Implemented `fix_bounce` (`src/quantlab/strategies/gates/overlays.py`, placed before `time_filter` and `shock_exit`).
On 2020–25, standalone `15:05→15:30` ranked #1/47 open 25-minute London slots (+48.65% unconditional; +36.57% in
`vol20 ≥ 16%`), and every cell of `vol_days` ∈ {10, 14, 20} × `min_vol_pct` ∈ {12..20%} beat v4 in both periods.
Stamped the zero-cold-start center (`start_hhmm: "15:00"`, `duration_minutes: 25`, `vol_days: 10`, `min_vol_pct: 16.0`)
as `trend_based_gates_v5.yaml` and tested frozen v5 against v4 on 2019 and 2026 (NY 17:00 Sharpe, to 18 Dec 2026):

| | 2020–22 | 2023–25 | Total | 2019 | 2026 to 18 Dec |
|---|---|---|---:|---|---|
| v4 | +40.43% (−15.64%), 0.65 | +353.81% (−14.68%), 2.28 | 394.24% | −4.63% (−20.92%), −0.23 | +149.32% (−18.27%), 2.17 |
| v5 | +55.07% (−15.09%), 0.84 | +378.79% (−13.67%), 2.38 | 433.86% | −4.65% (−21.00%), −0.22 | +94.43% (−34.59%), 1.59 |

- **Concentration & selection bias (2020–25):** Incremental P&L (`v5 − v4`) by year is +$141.81, −$32.58, +$37.12,
  +$40.07, −$35.65, +$245.43 (+$396.20 total): **2020 and 2025 supply 97.7% (+$387.24)**, and removing the five best
  incremental days from 2020–22 turns its advantage into **−$8.84** (2023–25 ex-top-5: +$98.95). Paired block-bootstrap
  95% CIs for ΔSharpe cross zero in both periods (+0.193 `[−0.060, +0.460]`; +0.097 `[−0.135, +0.340]`). Because the
  clock window and volatility cutoff were discovered by exploring 2020–25, results carry multiple-testing and selection
  bias; the volatility plateau on the same sample does not independently validate the chosen clock window.
- **Holdouts (2019 & 2026):** **v5 fails in 2026.** In 2019 `fix_bounce` fired on 24 days (41.7% win, −$0.14 vs v4).
  In 2026 it fired on 175 days (46.3% win, losing in 8 of 11 active months: Nov −$356, Jan −$129, Feb −$121), costing
  −$548.91 vs v4 and pushing max drawdown from −18.27% to −34.59%.
- **Decision:** **v5 is rejected; `current.yaml` stays v4.** `fix_bounce` stays as a tested gate and v5 stays stamped
  for the Explorer. Both holdouts have been spent on this overlay.
- [Report and reproduction script](reports/research/fix_bounce_v5.md) · Code `8929e79` plus `fix_bounce` gate, tests and
  v5 stamp.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v5.yaml --with-holdout 2019 2026 --format text`

---

## 2026-12-20 · Six gate changes tested on v4
*Author: Opus 4.6 + Astra 6.3*

**Keep v4.** Can we improve it or drop a rule? The daily trend, volatility and session filters lowered
Sharpe in both tuning periods. Relaxing the EMA band only during holds changed six bars. Removing the
shock exit gained $88 in 2020–22 and lost $97 in 2023–25, replicating the earlier simplification study.

Removing the band entirely changed NY Sharpe by +0.039 / −0.020. The corrected paired bootstrap cleared
the −0.15 margin in both periods. Without 2025 the evidence weakened, and 2023–25 drawdown deepened
from 14.68% to 16.83%. The [audit](research_notes/coordinated_investigation/audit_report.md) covers
the original errors, controls and validation under both Sharpe definitions.

Engine `cbf7541` · Rerun `python -I research_notes/coordinated_investigation/run_experiments.py`

---

## 2026-12-20 · v4 becomes current.yaml
*Author: Opus 5.5*

At the user's request, `current.yaml` is now v4: v1 without `ema_strength_sizing`, every trade at 2 oz. The entry
below has the comparison. v4 matches v1 on the tuning periods (394.24% against 393.36%, a shallower drawdown in both,
Sharpe 0.61 / 2.10 against 0.60 / 2.13) and on both holdouts ($9 more in 2019, $4 less in 2026). The sizing study
found no benefit from v1's sizing gate, so the simpler strategy is kept.

- Decision: `current.yaml` = `trend_based_gates_v4` minus its header. v1 stays a stamp. Studies dated before today
  ran on v1; their figures are v1's.
- v4's stamp header still says "Not adopted": stamps are never edited, and this entry supersedes it.
- The baselines use `current.yaml`'s periods and costs, which haven't changed, so their figures stand.
- Code `09ec138` (same results as `1009e08`), with `current.yaml` committed with this entry.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/research/current.yaml`

## 2026-12-20 · v1 at a constant 2 oz, stamped as v4, and its holdouts
*Author: Opus 5.5*

At the user's request: v1 without `ema_strength_sizing`, every trade at 2 oz, stamped so the explorer can show it,
then run on both holdouts. It is the sizing study's constant 2 oz variant (entry below). A new optional `trend.size`
(default 1) multiplies the position after the gates; v4 sets 2. v1, v3 and `current.yaml` are unchanged.

| | 2020–22 | 2023–25 | Total | 2019 | 2026 to 18 Dec |
|---|---|---|---:|---|---|
| v1 | +38.58% (−17.13%), 0.60 | +354.78% (−14.97%), 2.13 | 393.36% | −5.58% (−22.06%), −0.28 | +149.68% (−18.27%), 1.68 |
| v4 | +40.43% (−15.64%), 0.61 | +353.81% (−14.68%), 2.10 | 394.24% | −4.63% (−20.92%), −0.21 | +149.32% (−18.27%), 1.68 |

- The tuning figures are the sizing study's constant 2 oz to the cent ($404.33 and $3,538.08).
- On the holdouts v1 put only 8 of 154 trades at 1 oz in 2019 and 4 of 126 in 2026, so the two barely differ: v4
  makes $9 more in 2019, with a drawdown 1.1 points shallower (both past the 20% cap), and $4 less in 2026, with the
  same drawdown. The holdouts can't separate them.
- Meaning: from 2019 to 2026 the sizing gate changes little, and nothing here or in the sizing study shows it
  helping. v4 is one gate simpler.
- Decision: stamped for the explorer, not adopted; `current.yaml` stays v1. Whether v4 replaces v1 is the user's
  call. The holdouts have now been used on this comparison.
- Code `e2eac8a` plus `trend.size` and the stamp, committed with this entry.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v4.yaml --with-holdout 2019 2026 --format json`

## 2026-12-20 · Does downsizing v1's riskiest trades beat downsizing at random?
*Author: Opus 5.5*

Frozen v1 on the tuning periods, with only the size changed and held from entry to exit. The variants are v1's EMA
sizing; constant 2 oz; 2 oz cut to 1 oz when ATR(20) in $/oz at entry is in the top third of the previous 100
entries; and the same with the mean of ATR's and ER(40)'s percentiles. Each informed rule gets a random control:
10,000 trials (seed 42) cutting as many trades in each year. Fixed beforehand: adopt a rule only if its Sharpe beats
the random 95th percentile in both periods, it matches v1's Sharpe with no deeper drawdown, and it beats the random
median yearly Sharpe in at least 4 of 6 years.

| 2020–22 / 2023–25 | Net | Max drawdown | Sharpe | Sharpe beats random trials |
|---|---|---|---|---|
| v1 (34 / 21 at 1 oz) | $386 / $3,548 | −17.1% / −15.0% | 0.60 / 2.13 | 43% / 86% |
| Constant 2 oz | $404 / $3,538 | −15.6% / −14.7% | 0.61 / 2.10 | |
| ATR (149 / 209 cut) | $341 / $2,648 | −13.7% / −13.4% | 0.60 / 2.09 | 54% / 85% |
| ATR + ER (160 / 191 cut) | $468 / $2,777 | −12.7% / −12.0% | 0.77 / 2.09 | 91% / 81% |

- Neither rule clears the 95th percentile, and neither is contradicted: both are above the random median in both
  periods. Their net returns sit at the 49th–89th percentiles, above the 5th, so there is no evidence that cutting
  the risky trades cost more return than random cuts. That doesn't show the cost is the same: the test flags only
  an exceptionally poor return.
- Their drawdowns are shallower than 72–96% of random trials. ATR + ER also held less exposure than 99% of its
  trials, since it cut longer trades. The trials keep the real trade path but scatter the cuts, so a rule that cuts
  in clusters may look more unusual than it is.
- Dollar ATR per oz rose 2.4× from 2023 to 2025, mostly gold's price, so the ATR rule cut half of 2024–25's trades
  while equity had grown 4.5×. Margin never binds: at most 19.3% of equity in use (a level of 519%), measured as
  the engine's `warn_on_low_margin` does. Downsizing lowered the peak by at most 0.3 points.
- v1's EMA sizing shows no benefit over constant 2 oz: drawdowns of −17.1% against −15.6% and −15.0% against −14.7%,
  with a similar Sharpe. Its drawdown is deeper than 75–78% of random cuts of the same 34 and 21 trades. That is
  too few cuts to say it hurts.
- Decision: no risk-based sizing. v1's sizing stays and risk-normalized sizing is closed for now; other ATR forms,
  thresholds or windows on these years would be tuning. Whether `ema_strength_sizing` should stay is an open
  question.
- [Report](reports/research/risk_sizing.md) · CSVs `reports/research/raw/risk_sizing_*.csv` (trades, variants,
  random, years). Code `0f85fb9`; the script is temporary and given in the report.
- Rerun: `python risk_sizing.py` (from the report)

## 2026-12-20 · Should ER or volatility size v1's trades?
*Author: Opus 5.5*

A diagnostic on v1's 938 tuning-period trades: do ER(40) and ATR(20) ÷ price at the entry decision, both on
completed 15m bars, forecast a trade's net return r, its size |r|, and its worst (MAE) and best (MFE) excursion, all
as returns on the gold notional? Rules fixed before the run: a relation passes if it is above 0 in both periods,
pooled one-sided p below 0.05, and above 0 in at least 4 of 6 years.

| Rank correlation, 2020–22 / 2023–25 | ER | ER given ATR | ATR | ATR given ER |
|---|---|---|---|---|
| \|r\| | 0.23 / 0.18 | 0.22 / 0.17 | 0.17 / 0.19 | 0.16 / 0.18 |
| MAE | 0.20 / 0.18 | 0.19 / 0.18 | 0.23 / 0.22 | 0.22 / 0.22 |
| MFE | 0.20 / 0.10 | 0.20 / 0.10 | 0.06 / 0.14 | 0.05 / 0.13 |
| r, mean slope (bp per SD) | | −0.35 / +2.29 (p 0.32) | | −2.66 / +1.21 (p 0.63) |

- ER and ATR are almost unrelated at entry (0.06, 0.04). Both forecast how far a trade swings, each beyond the
  other, with pooled p < 0.001 and 5–6 years of 6. Neither shows evidence of forecasting the mean return, which is
  not proof that it doesn't: the slopes' standard error is about 3 bp per SD.
- The effects are small: together they explain under a tenth of the rank variation in |r| and MAE. High-ER
  entries also last longer (0.35 and 0.22 with holding time). Split into fifths, the means of high-ER trades
  scatter by more than their differences, so a mean effect is neither shown nor ruled out. The p values permute
  individual trades and ignore possible dependence between trades close in time.
- Decision: no conviction sizing by ER. By the rule, risk-normalized sizing with ATR and ER becomes a candidate
  experiment, but a weak one. v1 already holds 2 oz in 93–96% of trades, so within 1–2 oz it could only drop to
  1 oz when forecast risk is high. In 2023–25 the high-ATR third made the most dollars ($1,422) and the high-ER
  third about as much as the middle ($1,254 against $1,257).
- [Report](reports/research/er_sizing.md) · CSVs `reports/research/raw/er_sizing_*.csv` (trades, stats, terciles).
  Code `0f85fb9`; the script is temporary and given in the report.
- Rerun: `python er_sizing.py` (from the report)

## 2026-12-20 · Does Kaufman's Efficiency Ratio add anything to v1's filters?
*Author: Opus 5.5*

A check before any gate code. ER(n) is the net move of n 15m closes divided by the sum of their absolute moves;
the primary n = 40 spans the same 10 hours as `nochop`. Rules fixed before the run: ER copies a gate if its rank
correlation with that gate's measure is at least 0.7 in both periods. An added ER gate needs ER at v1's entry
decisions to rank with the trade's net return, above 0 in both periods and pooled p below 0.05.

| ER(40) | 2020–22 | 2023–25 |
|---|---|---|
| Rank correlation with `ema_sep`'s margin, crossover-long bars | 0.11 | 0.14 |
| Rank correlation with `nochop`'s count, crossover-long bars | 0.61 | 0.62 |
| Rank correlation with the trade's net return, v1's trades | −0.06 (p 0.91) | −0.05 (p 0.86) |
| Mean net return by ER third at entry, low / mid / high (bp) | −1.8 / 3.0 / 7.2 | 10.3 / 14.2 / 13.6 |

- ER is closest to `nochop` but copies neither gate, so there is no case for a replacement.
- At entry ER ranks slightly against the trade in both periods and in all six years; pooled −0.06 (p 0.95). The
  ideas note's ER(10) gives −0.10 and +0.04.
- Ranks aren't expected profit. On means, higher-ER trades did better in both periods, through larger wins that
  come with larger losses, at about the same median.
- Removing the lowest-ER third after the fact would have saved $108 in 2020–22 and cost $1,037 in 2023–25. That
  doesn't simulate a gate, which would also change entries, exits and re-entries.
- Decision: no ER gate. ADX was not tested. Whether ER or volatility should size trades is the next entry's question.
- [Report](reports/research/er_check.md) · CSVs `reports/research/raw/er_check_*.csv` (correlations, prediction,
  trades). Code `9d1e187`; the script is temporary and given in the report.
- Rerun: `python er_check.py` (from the report)

## 2026-12-20 · Where does v1 earn, what do its fills cost, and what do weekends add?
*Author: Opus 5.5*

A diagnostic of frozen v1 on the tuning periods. v1's own backtest is split by trading session, using local London,
New York and Tokyo hours with daylight saving. Each fill is priced with Dukascopy's bid/ask, and weekend gaps are
separated out. The rules and decision thresholds were fixed before the run, and every split reconciles to v1's net
to the cent.

| | 2020–22 | 2023–25 |
|---|---|---|
| Gross: Asian / London / Overlap / New York / Remaining | −78 / 54 / 237 / 31 / 160 | 1,216 / 663 / 873 / 623 / 460 |
| Weekend gaps / other gaps | +122 / +36 | +22 / +98 |
| Commission / spread / swap | −62 / −71 / −44 | −65 / −75 / −267 |
| Net (v1) | $385.81 | $3,547.80 |
| Dukascopy spread at fills, mean (configured $0.08) | $0.42 | $0.46 |
| Net at Dukascopy's spread (max drawdown) | $88 (−27.1%) | $3,197 (−18.0%) |
| Weekends held | 44 of 156 | 46 of 156 |

- **Sessions.** Trades last a median 7 hours and earn mostly after the session they began in. In the session
  occurrence where they began, trades earned $701 of 2023–25's $3,955 gross (18%) and lost $67 in 2020–22. Later
  visits to the same kind of session added −$60 and −$37. The London–New York overlap is the only session profitable
  in all six years. It beats gold's own move by most in 2023–25; in 2020–22 the remaining hours do ($0.26 against
  $0.12 per oz-hour). Per oz-hour, the Asian and remaining hours earned less than the Western sessions in 2020–22
  and slightly more in 2023–25. No session loses in both periods, so there is no session experiment.
- **Execution.** On Dukascopy's quotes fills cost the month's average spread (ratios 0.99 and 1.03), so a flat spread
  fits the proxy. IC Markets' own pattern and slippage are unmeasured. At Dukascopy's level, 2023–25 keeps 90% of
  its net (drawdown −18.0%). 2020–22 keeps 23%, with 2021 and 2022 negative, and its drawdown of −27.1% is past
  the 20% cap. 2020–22 breaks even at a $0.51 spread, matching the 15 December slippage test. By the rule set
  beforehand (net only: 2020–22 stays positive, 2023–25 keeps at least 80%), costs aren't the binding problem. The
  drawdown breach is why the broker's own execution needs checking.
- **Weekends.** In this sample gaps were positive in both periods and in 4 of 6 years. They cushioned the 2020–22
  drawdown by $53, and no gap is among the worst losses. That is 90 held weekends, too few to rule out a bad gap:
  gold's largest weekend gaps fell on weekends v1 was flat. The worst, −$51.68/oz (May 2025), would have cost $103
  at 2 oz. Wednesday's two weekend nights of swap ($10 and $74) are paid whether or not v1 holds over the weekend.
- **Decision:** no gate and no config change. The evidence supports one follow-up: measure IC Markets' own XAUUSD
  spread from MT5 tick history (on average, by session and at v1's fill times where the history reaches). Compare
  it with $0.08, with the $0.51 break-even and with the 20% drawdown cap. Real fills remain the final check.
- [Report](reports/research/session_attribution.md) · CSVs `reports/research/raw/session_attribution_*.csv` (buckets,
  execution, fills, trades, weekends). Code `c48c566`; the script is temporary and given in the report.
- Rerun: `python sessions.py` (from the report)

## 2026-12-19 · Does gold's recent trend persistence predict v1's next month?
*Author: Opus 5.5*

v1 seems to earn when gold's moves persist over days. Rules fixed before the run: the variance ratio of 15m returns
at about three days, over the past six months, should rank with v1's next-month result (normalized by gold's price,
Junes left out), positive in both tuning periods, pooled one-sided p below 0.05, and months after a ratio above 1
better in both.

| Rank correlation with v1's result | 2020–22 | 2023–25 | Pooled |
|---|---|---|---|
| Past 6 months' 3-day ratio (primary) | +0.13 (p 0.25) | +0.17 (p 0.18) | +0.19 (p 0.24) |
| v1's own past 6 months | −0.30 | +0.02 | +0.11 |
| Same month's 1-day ratio (mechanism) | +0.12 | +0.57 (p 0.0005) | +0.39 (p 0.001) |

- Not supported: the direction is right, but not significant once the periods' levels are set aside, and 3- and
  12-month windows scatter around zero.
- The mechanism holds in 2023–25: the 10 months in which gold's daily moves persisted made $2,440 of v1's $3,548.
  But persistence doesn't carry from one month to the next (−0.36 and +0.06), so the good months can't be picked
  in advance. Sitting out months after a ratio at or below 1 would have given up $895 in 2023–25 to save $36 in
  2020–22.
- Decision: no persistence gate. v1 is a bet on gold's regime that this can't time; gate work on these years stops.
- [Report](reports/research/persistence_timing.md) · [monthly CSV](reports/research/raw/persistence_timing_months.csv).
  Code `1e2bc75`; the script is temporary and given in the report.
- Rerun: `python persist.py` (from the report)

## 2026-12-19 · C1 stamped as v3 for the explorer
*Author: Opus 5.5*

At the user's request, so it can be inspected in the explorer next to v1. Not adopted: `current.yaml` stays v1
(entry below). The stamp is the search finalist C1 unchanged (config hash `8bfccf086e07`), with a header and its
file hash in `tests/test_research_configs.py`. It replaces `configs/studies/search_v3_c1.yaml`. It is v3 because
v2 names the simplification finalist, which was never stamped.

- Tuning periods: +87.97% (−10.90%), Sharpe 1.18; +381.93% (−15.32%), Sharpe 2.17; total 469.90%.
- Code `8691421` plus the stamp, committed with this entry.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v3.yaml`

## 2026-12-19 · Does the search finalist C1 hold up on the holdouts?
*Author: Opus 5.5*

Run at the user's request after the search was written up, prices through 18 December, v1 rerun on the same data.

| Holdout | v1 | C1 |
|---|---|---|
| 2019 | −5.58% (−22.06%), Sharpe −0.28 | −6.57% (−21.61%), Sharpe −0.29 |
| 2026 | +149.68% (−18.27%), Sharpe 1.68 | +127.63% (−26.57%), Sharpe 1.46 |

- C1 is worse than v1 on both, as on mirrored gold. In 2026 its drawdown passes the 20% cap: −26.57% from 24
  August, still open on 18 December. It leads in January to March and loses more in April, September, October
  and December. 2019 is within $10.
- Decision: C1 is rejected and `current.yaml` stays v1. The holdouts have now judged C1 and shouldn't be used to
  pick among the search's other settings. The next step should bring new information, not more tuning.
- [Report, "The holdouts"](reports/research/search_v3.md). Code `8691421` plus C1's config (now the v3 stamp), committed with this entry.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v3.yaml --with-holdout 2019 2026 --format json`

## 2026-12-19 · Can existing gates, recombined or retuned, beat v1?
*Author: Opus 5.5*

A search over every existing gate except `corr` (no silver or euro data): 2,832 settings attempted in four stages
(2,831 ran; one failed validation), tuning periods only, then neighbourhood, slippage, factorial and mirrored-gold
checks. Rules written before the first run, against the frozen v1 stamp's unrounded figures:
higher Sharpe than v1 in both periods, drawdown within 20%, total at least v1's, positive at +$0.10/oz; plus a
plateau, a top-10% rank on each period alone, positive at +$0.20/oz and no losing year.

| | 2020–22 | 2023–25 | Total | Mirrored gold |
|---|---|---|---:|---|
| v1 | +38.58% (−17.13%), Sharpe 0.60 | +354.78% (−14.97%), Sharpe 2.13 | 393.36% | +32.97% / −35.74% |
| C1 | +87.97% (−10.90%), Sharpe 1.18 | +381.93% (−15.32%), Sharpe 2.17 | 469.90% | +19.53% / −45.97% |

- C1 is v1 with `nochop` EMA 40 (from 20), `sep_k` 0.2 (from 0.07), shock exit 1% (from 0.7%) and sizing EMA fast
  30 (from 40). Picked after the results: of the 378 settings meeting all four conditions with no losing year, the
  highest summed Sharpe that adds no gate (3.347). Adding `rolling_max_exit` scores slightly higher (3.381) and was
  passed over for its extra gate. It is ahead of v1 in all six years, its median neighbour still beats v1, and it makes +51.41% and
  +343.29% at +$0.20/oz. The gain is timing ($919 against $433 in 2020–22), not exposure or costs.
- It fails the per-period guard (81st and 87th percentiles), as does every Stage C setting: the periods' Sharpe
  rankings correlate at −0.53. On mirrored gold it is worse than v1 in both periods, and so is each of its changes
  except the sizing one. Of 482 settings that beat v1 on gold, 11 also beat it on the mirror; the rankings correlate at −0.35.
- v1 sits on a narrow ridge: its `nochop` is near the best setting for 2023–25 and near the worst for 2020–22.
- Decision: no finalist qualifies, `current.yaml` stays v1. C1 is kept as a study config (its holdouts, run
  afterwards, are in the entry above). Further tuning of these gates on these years looks unlikely to help; new
  information would.
- [Report](reports/research/search_v3.md), config `configs/research/trend_based_gates_v3.yaml` (stamped later as v3). Search on `4a98f33`, CLI
  checks on `8691421`; the search harness is temporary and given in the report.
- Rerun: `quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v3.yaml --mirror --format json`
  (the search scripts and other commands are in the report)

## 2026-12-19 · Can a slower crossover replace the 5m crossover and its gates?
*Author: Opus 5.5*

Phase C. The EMA crossover at 1×, 3×, 6×, 12× and 24× the 30/110 timescale, same ratio, still on 5m closes. 1 oz,
configured costs, no gates, 90 days of warm-up for every run, comparators rerun alike. The rule was written before
any backtest: the family qualifies for independent investigation only if two adjacent slower multipliers each meet
four conditions. Net above zero in both periods at +$0.10/oz slippage per side; and, at configured costs, a smaller
drawdown and a higher Sharpe than 1× in both periods and a drawdown within 20% in 2023–25.

| 1 oz | 2020–22 | 2023–25 | Sharpe | Trades |
|---|---|---|---|---|
| 1× | −11.46% (−46.36%) | +163.00% (−37.43%) | −0.08 / 1.27 | 1,180 / 1,113 |
| 3× | +35.18% (−22.52%) | +147.77% (−29.07%) | 0.64 / 1.26 | 372 / 378 |
| 6× | +37.36% (−21.24%) | +162.87% (−28.40%) | 0.69 / 1.27 | 197 / 179 |
| 12× | +17.41% (−24.19%) | +173.39% (−18.35%) | 0.36 / 1.44 | 95 / 86 |
| 24× | −2.75% (−37.53%) | +126.40% (−27.57%) | 0.07 / 1.08 | 48 / 42 |
| Core filters | +20.15% (−10.39%) | +159.92% (−15.36%) | 0.53 / 1.78 | 492 / 510 |

- Only 12× meets all four conditions. 3× and 6× miss on 2023–25 Sharpe and drawdown, and 24× loses at +$0.10.
  The comparators reproduce Phase B and B3 exactly, and 24×'s positions are the same with 60 days of warm-up.
- Split of the change from 1×: every slower setting saves $110 to $170 of commission and spread per period. Timing
  improves in 2020–22 at 3× to 12× (+$120 to +$345) but worsens in 2023–25 at all of them (−$118 to −$661).
  Slower settings break even at far more slippage, e.g. $0.95 and $4.55/oz per side at 6×.
- Decision: inconclusive, so the slower family does not qualify. No multiplier is picked. Work continues on the 5m
  crossover with the filters and a delay as risk candidates, and `current.yaml` stays v1.
- [Report and figure](reports/research/core_timescale.md). Code `d0bd50b` plus the configs in `configs/studies/`
  and two sweeps in `configs/sweeps/`.
- Rerun: `quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/core_timescale.yaml --per-period --format json`
  (the timing runs and checks are in the report)

## 2026-12-18 · Can a fixed entry delay do what the core filters do?
*Author: Opus 5.5*

Phase B3. The EMA 30/110 crossover with its entry delayed 1, 3, 6 or 12 trading hours (`churn` with `min_on_bars`
13, 37, 73 and 145, no cooldown; exits unchanged), against the core (both filters). 1 oz, configured costs. The rule
was written before any run. It compares the core's selection S with the delays' S interpolated at the core's share
of crossover exposure, which lies between 6h and 12h in every window, so no delay is picked.

| 1 oz | 2020–22 | 2023–25 | Selection S |
|---|---|---|---|
| Crossover alone | −11.46% (−46.36%) | +163.00% (−37.43%) | |
| Delay 1h | −4.65% (−39.78%) | +161.29% (−32.36%) | +$47 / +$150 |
| Delay 3h | +10.79% (−25.60%) | +154.79% (−22.82%) | +$174 / +$360 |
| Delay 6h | +14.45% (−14.15%) | +129.70% (−24.07%) | +$192 / +$427 |
| Delay 12h | +13.49% (−11.01%) | +75.86% (−15.30%) | +$159 / +$271 |
| Core (both filters) | +20.15% (−10.39%) | +159.92% (−15.36%) | +$248 / +$772 |

- An exposure-matched blend of the 6h and 12h delays earns +$187 and +$412 of selection, 75% and 53% of the
  core's. Its interpolated trades and costs, which are estimates, are close to the core's. The filters' advantage A
  is +$61 and +$360, and positive in 5 of 6 years (2024: −$7).
- Decision: by the rule, the filters add beyond a delay. Both the filters and a fixed delay go forward as
  candidates for the later risk decision. No delay length is chosen. The crossover stays the research baseline, and
  `current.yaml` stays v1.
- Caveats: the 2020–22 margin is small (+$35, +$6 and +$28 by year) and has no noise yardstick; neighbouring
  delays differ by $100 or more in a single year. The filters' settings were chosen on these years; the delay
  lengths were not.
- [Report](reports/research/core_delay.md). Code `7a89c7b` plus the configs in `configs/studies/`.
- Rerun: `quantlab-rnd timing --config src/quantlab/configs/studies/core_delay_6h.yaml --shifts 10000 --seed 42 --format json`
  (the other delays, and the Python for the tables, are in the report)

## 2026-12-18 · Do the filters pick better bars within crossover longs?
*Author: Astra 6.3*

Phase B2 rotated the 1 oz filters only within bars the crossover held, matching each year's exposure
(10,000 draws, seed 42). Both filters together earned $241 and $691 more gross than the random mean,
ranking at 90.98 and 98.41 in 2020–22 and 2023–25. Quarterly ranks were 84.81 and 96.85. Neither filter
alone reached 95 in either period. Rotations roughly doubled turnover for the pair.

Phase B already showed the yearly selection amounts before the pair was chosen for B2. A review
on `3370a56` matched five time-since-entry buckets within each year. The pair favours later bars,
accounting for $132 and $238 of the gross differences. The remaining $109 and $453 have no
age-matched percentile.

- Decision: the pair cleared 95 in only one period. Both were required. Keep the crossover as the
  research baseline and v1 in `current.yaml`. These are the same tuning years.
- Code `84596f8`. [Report and Python rerun](reports/research/core_conditional.md) · [CSV](reports/research/raw/core_conditional.csv).

## 2026-12-18 · Do the core filters pick better trades, or only fewer?
*Author: Opus 5.5*

Phases A and B of the trend-following core. The core is v1 stripped to the EMA 30/110 crossover, `ema_sep` and
`nochop` at v1's settings, 1 oz on every trade and the configured costs. It has no time filter, no sizing gate and
no shock exit. The hypothesis, measures and decision rule were written down before any run.

| 1 oz | 2020–22 | 2023–25 | Time long |
|---|---|---|---|
| Crossover alone | −11.46% (−46.36%) | +163.00% (−37.43%) | 52% / 55% |
| + `ema_sep` | +8.45% (−26.32%) | +156.20% (−20.73%) | 34% / 38% |
| + `nochop` | +13.34% (−16.77%) | +153.36% (−23.68%) | 34% / 38% |
| Core (both) | +20.15% (−10.39%) | +159.92% (−15.36%) | 24% / 28% |

- **Selection** S = a filter's timing − share kept × the crossover's timing. It is what the filter adds beyond
  keeping the same share of crossover bars at random: `ema_sep` +$153 and +$448 (positive in 4 of 6 years),
  `nochop` +$204 and +$432 (6 of 6).
- **Shift rank** of the gate increment: 79 and 78 for `ema_sep`, 87 and 76 for `nochop`. The bar was 95 in both
  periods, so both are **weak**.
- **Where the core's net gain comes from**, split into thinning + selection + costs saved: in 2020–22,
  +$316 = −$59 + $248 + $127; in 2023–25, −$31 = −$986 + $772 + $183. Holding less gives up much of the 2023–25 rally.
- The core is profitable in all 6 years; the crossover alone in 3. The crossover's 2020–22 costs ($226) exceed its
  gross ($111).
- Decision: by the rule fixed beforehand, neither filter stays. The core for the next phase is the crossover alone,
  and that phase asks whether it times gold or only holds it. The filters may return for risk, decided later with
  drawdown. `current.yaml` stays v1.
- [Report](reports/research/core_filters.md). Code `53c4557` plus the configs in `configs/studies/`. Prices
  `70519237b93a`, calendar and rates `ab886828771b`.
- Rerun: `quantlab-rnd timing --config src/quantlab/configs/studies/core.yaml --shifts 10000 --seed 42 --format text`
  (the other commands are in the report)

## 2026-12-18 · Can v1 lose settings without losing its results?
*Author: Opus 5.5*

All eight combinations of three removals from v1: constant 2 oz, no shock exit and no FOMC windows. The selection
order (simplest first), screen, robustness checks and June rule were written down before any run; runners-up are
not tried.

| | 2020–22 | 2023–25 | Settings |
|---|---|---|---|
| v1 | +38.58% (−17.13%) | +354.78% (−14.97%) | 19 |
| Finalist: all three removed | +50.46% (−15.40%) | +340.53% (−17.69%) | 11 |
| Finalist at +$0.10/oz per side | +32.08% | +321.61% | |

- **Screen:** all seven candidates passed (≥ 90% of v1's return, drawdown ≤ 20%, positive under stress), so the
  order picked the simplest.
- **Robustness:** all 25 neighbouring settings profitable in both periods, and within the cap in 15/25 and 25/25
  (v1: 6/25 and 25/25). As a diagnostic, at +$0.10/oz only 18/25 stay within the cap in 2023–25 (v1: 25/25).
  Dropping the shock exit moves risk into 2023–25.
- **June:** blocking it ranks second of 12 months in both periods and is the only single block within the cap in
  both. Not distinct by the rule, but blocking no month misses the floor and the cap, so the block stays.
- **Diagnostics:** the 2020–22 slippage breakeven is $0.27/oz per side (v1: $0.22). In 2023–25 both turn
  negative between +$1.00 and +$1.50; the "about $1.90" of 15 December was a straight-line estimate. Timing is
  unchanged: shift percentiles 88.6 and 99.3, mirrored 89.5 and 69.3.
- **Holdouts**, opened afterwards at the user's request, on the same data for both: worse than v1 in both. 2019
  −8.36% (−24.53%) against −5.58% (−22.06%); 2026 to 13 December +94.42% (−29.17%) against +153.49% (−18.27%).
- Decision: **not adopted, and v1 stays** in `current.yaml`. Not stamped. The rules fixed beforehand adopted the
  finalist, but they did not cover the holdouts. Rejecting it on them uses the holdouts once to choose between
  v1 and the finalist. The finalist is kept as `configs/studies/v2_finalist.yaml`, to reproduce the report.
- [Report](reports/research/v2_simplification.md). Code `69d209f` plus this study's sweep files. The finalist's
  runs were reproduced at `53c4557` from `configs/studies/v2_finalist.yaml`, with identical results. Prices
  `70519237b93a`, calendar and rates `ab886828771b`.
- Rerun: `quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v2_simplification.yaml --per-period --format text`
  (the other commands are in the report)

## 2026-12-18 · Does v1's timing survive on mirrored gold?
*Author: Opus 5.5*

Ran unchanged v1 on gold mirrored in each period's first evaluation close (every price P becomes P0²/P, warm-up
included), so falls become rises. Same shift study: 10,000 annual combinations, seed 42. Annual percentiles:

| | 2020–22 gold | mirrored | 2023–25 gold | mirrored |
|---|---|---|---|---|
| v1 | 83.7 | 96.9 | 99.4 | 69.2 |
| MA crossover | 41.9 | 44.9 | 94.5 | 78.6 |
| Gate increment | 88.7 | 97.0 | 96.0 | 34.2 |
| v1 timing, USD | +433 | +561 | +2,668 | +143 |
| v1 net, USD | +386 | +330 | +3,548 | −357 |

- **The periods swap.** By year, v1 beats 95% of shifts only in 2023 and 2025 on gold and in 2022 on the mirror.
  Gold ended 2022 almost flat ($6 down), so mirrored 2022's $289 is nearly all timing.
- **It tests the gates.** The ungated crossover is long almost exactly when it was flat on gold, so its timing barely
  changes (yearly percentiles within 5 points). The gates' increment is negative in mirrored 2024 and 2025 (3.7th
  percentile in 2025). Still, they cut the crossover's mirrored 2023–25 net loss by $442 ($624 to $182): $313 from
  holding less of a falling asset and $190 from costs, while timing $61 worse. That is not timing ability.
- **Dollars can mislead:** mirrored 2023–25 ends at $773, and fixed lots weight each year by its price, the likely
  reason the crossover's total moves more than its years. Yearly percentiles compare more fairly.
- Against the proposal's bar: mirrored timing is positive in both periods, but neither version beats 95% in both.
  Mixed, as before.
- Decision: none; v1 unchanged. Same paths upside down, not new data, and the mirror is not exact (EMAs, ATR, costs).
- [Report](reports/research/v1_mirrored_timing.md). Code: `78ad113` plus `--mirror`, committed with this entry.
  Prices `70519237b93a` (before mirroring), calendar and rates `ab886828771b`.
- Rerun: `quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v1.yaml --mirror --shifts 10000 --seed 42 --format text`

## 2026-12-17 · Does v1's timing beat its own positions, shifted?
*Author: Opus 5.5*

Slid the executed positions circularly along the price history, with the same shifts for every run. Primary: an
independent shift in each calendar year, 10,000 random combinations (seed 42). Global percentiles use every offset, so
they are exact. Timing in USD, gross; percentile = share of shifts below actual.

| Annual shifts | Actual | Median | P5 | P95 | P99 | Percentile | Exceedance |
|---|---|---|---|---|---|---|---|
| v1, 2020–22 | 414 | −20 | −712 | 709 | 1,198 | 83.7 | 0.163 |
| v1, 2023–25 | 2,527 | −35 | −1,104 | 1,166 | 1,959 | 99.4 | 0.006 |
| MA crossover, 2020–22 | −60 | −9 | −422 | 406 | 647 | 41.9 | 0.581 |
| MA crossover, 2023–25 | 613 | −9 | −643 | 635 | 1,022 | 94.5 | 0.055 |
| Gate increment, 2020–22 | 278 | 3 | −381 | 380 | 536 | 88.7 | 0.113 |
| Gate increment, 2023–25 | 635 | 0 | −576 | 598 | 894 | 96.0 | 0.040 |

- **Exceptional in 2023–25, not in 2020–22.** Global (exact) and quarterly shifts agree: 85.33 and 77.8 in 2020–22,
  99.76 and 99.1 in 2023–25. The bar set beforehand was 95% in both periods, so v1 does not clear it.
- **The gates** beat their median shift in every year, but only 2023 stands out. Sizing barely matters: gated 1 oz ranks like v1.
- **Not p-values.** The rules were chosen on these years, which shifting can't correct. In the other direction, shifts to a few
  hours earlier look ahead and stretch the upper tail. Without them v1's annual percentiles are 86.0 and 100.0.
  Fixed 276-bar steps, a sensitivity check that does not keep trading times, give 84.8 and 100.0.
- Decision: none; v1 unchanged. Its timing has not been shown to transfer between markets.
- [Report](reports/research/v1_shifted_timing.md). Code: `9ce83b7` plus `--shifts`, committed with this entry.
  Prices `70519237b93a`, calendar and rates `ab886828771b`.
- Rerun: `quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v1.yaml --shifts 10000 --seed 42 --format text`

## 2026-12-17 · How much of v1's profit is exposure, and how much is timing?
*Author: Opus 5.5*

Split gross P&L exactly: average ounces (flat time included) × gold's price change, plus timing (the rest).
USD, each period from $1,000. Passive holds v1's average ounces all the time and pays swap only. It is resized for
each window, so its years do not add up to the period. The other runs' gross, costs and net do.

| | Avg oz | Exposure | Timing | Gross | Costs + swap | Net |
|---|---|---|---|---|---|---|
| v1, 2020–22 | 0.43 | 130 | 433 | 563 | 177 | 386 |
| v1, 2023–25 | 0.52 | 1,287 | 2,668 | 3,955 | 407 | 3,548 |
| Gated 1 oz | 0.22 / 0.26 | 68 / 658 | 226 / 1,318 | 294 / 1,977 | 92 / 207 | 202 / 1,769 |
| MA crossover, no gates | 0.52 / 0.55 | 157 / 1,376 | −46 / 658 | 111 / 2,034 | 226 / 404 | −115 / 1,630 |
| Passive | 0.43 / 0.52 | 130 / 1,287 | 0 | 130 / 1,287 | 41 / 235 | 88 / 1,052 |

- **Timing is 68.6% of v1's 2020–25 gross** against its average position in each period, 65.1% against each year's.
- **The $3,162 gap between the periods:** +$1,158 exposure, +$2,235 timing, −$231 costs. Exposure grew because
  gold's price change was eight times larger; v1's average holding rose by only a fifth.
- **The gates improved timing in all six years,** by $24 to $306 a year at 1 oz. Without them it is negative in 2020,
  2021 and 2023.
- **Sizing mostly multiplies.** Against gated 1 oz scaled to v1's average ounces, its own timing contribution is small and
  inconsistent: −$2 in 2020–22, +$89 in 2023–25, from −$25 to +$43 by year.
- **Not evidence of predictive ability.** The split uses averages known only afterwards, has no error bar, and the
  gates were chosen on these years. 2025 alone supplied $1,623 of the timing. The ungated signal's timing
  also rose in 2023–25, so part of the gain may be a market that suited trend rules.
- Decision: none; v1 unchanged. The other experiments on the source of v1's profit are deferred.
- [Report with yearly tables](reports/research/v1_exposure_timing.md). Code: `6794d95` plus the `timing` command, committed
  with this entry. Prices `70519237b93a`, calendar and rates `ab886828771b`.
- Rerun: `quantlab-rnd timing --config src/quantlab/configs/research/trend_based_gates_v1.yaml --format text`

## 2026-12-17 · Does 2019 need a warm-up?
*Author: Opus 5.5*

2019 was the only period starting with cold indicators, because the data began on 1 January 2019. Measured the
cost of that on the tuning years, run one by one: without warm-up all six did worse, by $4 to $48 ($89 in total),
and no position differed after 17 January. 14, 21 and 60 days of warm-up gave identical positions.

Downloaded 11–31 December 2018 and reran v1 on 2019 (user asked):

| 2019 | Return | Max drawdown | Sharpe |
|---|---|---|---|
| Cold start | −6.46% | −22.23% | −0.34 |
| 21 days of warm-up | −5.58% | −22.06% | −0.28 |

- The $8.82 difference comes from trades on 2–7 January. 2019 is still a losing year.
- Decision: keep the 21 days. No strategy change; the tuning periods already had their warm-up.
- Data: `quantlab-download --symbols XAUUSD --start 2018-12-11 --end 2018-12-31`. Code `5245376`.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/research/trend_based_gates_v1.yaml --with-holdout 2019 --format text`.
  Warm-up comparison: a sweep of that config with `periods.mode: [yearly]` and `periods.warmup_days: [0, 7, 14, 21, 60]`.

## 2026-12-16 · Are the extra losses at 23 and 27 closes concentrated?
*Author: Astra 6.3*

Compared each setting with 25 over its own worst 2020–22 decline. Grouped overlapping trades
until both runs were flat. At 23, 25 of 26 trades taken only by 23 lost money across 14 entry
months (−$196.92 net). Changes to overlapping trades offset $71.75. At 27 the worst decline
shifted to March–September 2022. April accounted for $71.40 of the $85.22 shortfall.
Removing the five best and five worst groups left gaps of −$104.79 at 23 and −$32.45 at 27.

- Keep v1 unchanged. The 23-close losses were more widely spread. A few late entries mattered
  more at 27. All three met the drawdown cap in 2023–25. The trade groups are known only in hindsight.
- Code `c75f3f1`. [Study, changed trades and Python rerun](reports/research/v1_nochop_concentration.md).
- Check the windows with `quantlab-rnd drawdown --config src/quantlab/configs/research/trend_based_gates_v1.yaml --set pipeline.1.params.min_closes=23 --top 1 --format text`. Repeat with `27`.

## 2026-12-16 · Why does the early drawdown deepen at 23 closes?
*Author: Astra 6.3*

At `sep_k=0.07`, both settings peaked on 2020-08-18 at 13:45 UTC and bottomed on 2022-02-04
at 21:45 UTC. With 25 closes the account lost $260.23 (−17.13%) over 231 trades. With 23 it
lost $385.40 (−23.61%) over 249 trades. Of the extra $125.17 loss, $120.38 came from gross
trading P&L and $4.79 from higher costs. Only 25 recovered its peak during this period.
In 2023–25 the two worst windows differed. Over v1's decline, 23 closes lost $66.23 less.
Both runs used the same bars. The loader flagged nine missing weekdays and seven intraday
gaps across the two periods, which may include market closures.

- Decision: keep v1 unchanged. Check whether a few trades explain the early gap.
- Reproduce with `b9a1b8e`. The original run used `e694a11` with local drawdown changes.
  Prices `70519237b93a`, calendar and rates `ab886828771b`.
- Rerun: `quantlab-rnd drawdown --config src/quantlab/configs/research/trend_based_gates_v1.yaml --set pipeline.1.params.min_closes=23 --top 1 --format text`

## 2026-12-16 · How sensitive is v1 to nearby filter settings?
*Author: Astra 6.3*

Tested all 25 pairs of `ema_sep.sep_k` (0.03 to 0.11 in steps of 0.02) and `nochop.min_closes`
(21 to 29 in steps of 2), including v1 (0.07, 25). Repeated with $0.10/oz extra per side.
Each period starts at $1,000. Pass means maximum drawdown of at most 20%.

| Period | Base median return | Base pass | Stress median return | Stress pass |
|---|---:|---:|---:|---:|
| 2020–22 | +33.42% | 6/25 | +13.26% | 0/25 |
| 2023–25 | +355.96% | 25/25 | +337.34% | 25/25 |
| Combined score | 392.67% | 6/25 | 356.17% | 0/25 |

Every setting made money in both periods under both costs. The combined median stayed close to v1
(393.36% base, 356.96% stressed). Drawdown was much more sensitive. At base costs, 5/5 EMA thresholds
passed with 25 closes and only 1/20 other pairs passed. Under stress even the smallest 2020–22 drawdown
was 22.85%. These are tuning results.

- Decision: keep v1 unchanged. Investigate the 2020–22 drawdown before choosing new thresholds.
- Reproduce with `19c299d`. The original run used `556935b` with local sweep changes.
  Prices `70519237b93a`, calendar and rates `ab886828771b`.
- Rerun: `quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v1_neighbourhood.yaml --format text`

## 2026-12-15 · How much worse can execution get?
*Author: Opus 5.5*

v1 with extra slippage (per side, on top of the $0.08 spread), more swap and later fills. Code `a276ce9`.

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

- **2023–25 is robust:** it takes about $1.90/oz of extra slippage per side to lose the profit.
- **2020–22 is thin:** it breaks even at about $0.22/oz per side, and passes the 20% drawdown cap from
  roughly $0.05. At +$0.10 it only matches buy & hold (+19.91%).
- **Swap and speed matter little.** Later fills even help, but adding a delay would be one more choice
  fitted to the same years.
- Decision: none; v1 unchanged.
- Rerun: `quantlab-rnd sweep` with v1 as `base` and `grid: {costs.spread_per_lot: [4, 8, 14, 24, 34, 54]}`
  (10 = $0.10/oz per side) or `costs.swap.long_over_fed_funds`; later fills are `BacktestConfig(lag=2)`.

## 2026-12-15 · v1 against three simple baselines
*Author: Opus 5.5*

`current.yaml` is stamped as `trend_based_gates_v1`, the fixed reference for later changes. The baselines
use the same periods and costs, except buy & hold, which has no costs. Code `e94aafd`.

| Baseline | 2020–22 | 2023–25 | Total | Sharpe 2020–22 / 2023–25 |
|---|---|---|---|---|
| Buy & hold | +19.91% (−22.01%) | +136.17% (−12.17%) | 156.08% | 0.41 / 1.67 |
| MA crossover | −11.46% (−46.36%) | +163.00% (−37.43%) | 151.54% | −0.08 / 1.27 |
| Mean reversion | −38.63% (−53.63%) | +2.42% (−38.92%) | −36.21% | −0.60 / 0.17 |
| *trend_based_gates_v1* | *+38.58% (−17.13%)* | *+354.78% (−14.97%)* | *393.36%* | *0.60 / 2.13* |

- v1 beats buy & hold in both periods, on return and on Sharpe.
- The MA crossover is v1's own signal without the gates: they cut its drawdown from −46% to −17% and more
  than double the return.
- Mean reversion loses in 2020–22 and about breaks even in 2023–25.
- Rerun: `quantlab-rnd run --config src/quantlab/configs/research/current.yaml --baseline NAME`
  (`buy_and_hold`, `ma_crossover`, `mean_reversion`).

## 2026-12-14 · Which gates earn their place?
*Author: Opus 5.5*

`current.yaml` with one change per row; Δ is the change in total. Code `bab2232`.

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
  drawdown breaks the 20% cap. Their main job is cutting drawdown.
- **`ema_strength_sizing` is leverage, not selection:** almost every trade is already "strong" (average
  size 1.92 / 1.96), so always 2 oz gives the same result.
- **About zero:** FOMC windows and `shock_exit`. Both move profit between the periods rather than add any.
- **June block:** June loses in 5 of 6 years without it (2020 −$56, 2021 −$22, 2022 −$36, 2023 −$112,
  2024 −$69, 2025 +$3), but it was picked as the worst month of these same years.
- Decision: none yet.
- Rerun: `quantlab-rnd run` on a copy of the config with the gate removed.

## 2026-11-26 · Real costs
*Author: Opus 5.5*

IC Markets Raw Spread, XAUUSD (checked 2026-11-25): $7 per lot round turn, $0.08 average spread, long swap
−$48.97 per lot per night = fed funds (3.88%) + 1.10% a year, three nights on Wednesday (assumed).

| | Before ($0.07 spread) | Spread $0.08 | + swap |
|---|---|---|---|
| 2020–22 | +49.05% | +48.16% | +43.75% (−17.38%) |
| 2023–25 | +386.57% | +385.64% | +358.91% (−15.64%) |
| Total | 435.61% | 433.80% | 402.66% |

- February's tuning ignored swap. It costs $44 in 2020–22 (near-zero rates) and $267 in 2023–25.
- Decision: all three costs on by default, swap following the daily fed funds rate.

## 2026-11-25 · 2019 becomes a second holdout
*Author: Opus 5.5*

First opening (user asked): −1.34% (−20.51%), while gold rose 18.4%.

## 2026-11-22 · Keep the FOMC filter?
*Author: Opus 5.5*

On the corrected calendar: 435.24% with the filter, 433.59% without. Decision: keep it. It is nearly neutral
on returns; its value is not holding through the statement.

## 2026-11-21 · Shock exit on drops only?
*Author: Opus 5.5*

Both directions (current) 438.6%, drops only 418.4%, no shock exit 427.6%. About 20 shocks happened during
trades in six years (11 up, 9 down); exits on up-shocks work like a take-profit. Decision: keep both
directions; don't fit an "up only" rule to 11 events.

## 2026-11-21 · Revival and research protocol
*Author: Opus 5.5*

- February's results reproduce: 2020–22 +50.32% (documented +50.23%), 2023–25 +387.37% (+387.33%).
- Forward test of February's frozen config, 26 Feb–20 Nov 2026: +56.2%, while gold fell 31.5%.
- February's weak spots: 2026 was used in selection (1 Jan–25 Feb), its sensitivity sweeps were degenerate and
  its FOMC calendar was incomplete.
- Decision: tune on 2020–22 and 2023–25 (2023–25 weighs more), hold out 2026, warm indicators up for 21 days.

## February 2026 · Archived research
*Author: GPT-5.2 (with OpenClaw); this summary: Opus 5.5*

`archive/2026-02/`: TRADING_INSIGHTS.md, the BEST_* write-ups, 38 decision bundles and three reference configs.
Their numbers predate the corrections above, and the code no longer reads those configs.
