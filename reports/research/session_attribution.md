# Where does v1 earn, what do its fills cost, and what do weekends add?

20 December 2026 · XAUUSD · v1 (frozen stamp) · tuning periods only

**Nothing here calls for a new gate. v1 earns around the clock, not in one session: its trades last a median seven
hours and earn most of their money after the session they began in. The London–New York overlap is the only
session that is profitable in all six years. In this sample weekends were a small, positive part of the return: v1
held over 90 of 312 (28–29%), the gaps added $122 and $22, and no weekend gap is among the worst losses. Ninety
weekends can't rule out a large gap, though: gold's biggest weekend gaps fell on weekends v1 was flat. Execution is
the open question. Dukascopy's spread at v1's fills averages $0.42–0.46, more than five times the configured $0.08.
On those quotes v1 fills at ordinary moments (its fills cost the month's average spread), but that is a proxy
result; IC Markets' own spreads and fills are unmeasured. At Dukascopy's level 2023–25 keeps 90% of its net, but
2020–22 keeps $88 of $386 and its drawdown deepens from −17% to −27%, past the 20% cap. By the rule set beforehand
(net only) costs aren't the binding problem, but 2020–22 stays within the cap only if IC Markets' real costs stay
well below Dukascopy's.**

## Rules fixed before any run

Written before any attribution was computed. What I had already seen: v1's net per period and per year (earlier
studies), and, while checking the file format, the Dukascopy spread in the first five minutes of 2 January 2020
(00:00–00:04 UTC: $0.24–0.31).

**Scope.** Diagnostic only: frozen v1 (`trend_based_gates_v1.yaml`), 2020–22 and 2023–25. No new gate, no tuning,
no holdout, no change to code or configs. Every number comes from v1's own backtest, rearranged.

### Definitions

**Bars and sessions.** A 5m bar stamped T covers (T−5m, T] and gets the session of its start, T−5m, read on local
clocks (IANA zones, so each date's daylight saving applies). All session edges are whole local hours, so no bar
straddles one. In order of precedence:

1. **Overlap:** London 08:00–17:00 (Europe/London) and New York 08:00–17:00 (America/New_York) both open.
2. **London:** London 08:00–17:00, outside the overlap.
3. **New York:** New York 08:00–17:00, outside the overlap. It ends at gold's daily close (17:00 New York).
4. **Asian:** Tokyo 09:00–18:00 (Asia/Tokyo, no daylight saving: 00:00–09:00 UTC), outside the above.
5. **Remaining:** everything else, in practice the reopen at 18:00 New York until 09:00 Tokyo.

In UTC that is, in winter: Asian 00–08, London 08–13, overlap 13–17, New York 17–22, remaining 23–24. In summer: Asian
00–07, London 07–12, overlap 12–16, New York 16–21, remaining 22–24. In the weeks when only one of the US and UK has
changed clocks (about three in March, one around the start of November) the overlap is 12–17 UTC.

**Closures.** When two consecutive bars are more than 5 minutes apart, the price change across the pause (the next
bar's open minus the last close) is a *gap* and belongs to no session. A gap that contains a Saturday (UTC) is a
*weekend gap*; every other one (the daily 17:00–18:00 New York break, holidays, holes in the data) is an *other gap*.
The rest of that bar, close minus open, goes to its session. Between consecutive bars the whole close-to-close change
goes to the bar's session.

**Identity.** For each period: v1's net = Σ session gross + weekend gaps + other gaps − commission − spread − swap.
Gross P&L of a bar is the position held into it times its price change, as in the engine. This must match v1's final
equity minus $1,000 to the cent (2020–22 $385.81, 2023–25 $3,547.80).

**Origin vs earnings.** A trade runs from flat to flat; its origin is the session of its entry fill. Each trade's
gross P&L is split by the session of the bars that earned it, giving an origin × earning matrix.

**Exposure, turnover, costs.** Exposure is oz-hours held per session (gaps excluded). Turnover is lots traded per
session of the fill (a fill at bar T's close belongs to T's session), including size changes between 1 and 2 oz.
Commission and spread go to the fill's session. Swap is charged at the 17:00 New York rollover and is reported on
its own, not by session.

**Benchmark.** Gold's own move per session: 1 oz held all the time, the same split. It shows how much of v1's session
pattern is just gold's drift by time of day.

**Historical spread.** For each fill at bar T: the Dukascopy spread (ask − bid) of the last minute inside the bar,
normally T−1m, the same quote whose mid is the fill price. The fill then costs |Δoz| × spread/2, as the config
assumes (fills at mid, half the spread per side). This replaces the configured $0.04/oz per side; commission, swap,
fill times and positions stay as they are. No re-simulation is needed if v1's margin check never blocks an entry
(checked). Dukascopy is a proxy for IC Markets: its level can differ, its pattern by time of day probably carries over.
Because the level may not carry over, I also report a level-free measure: the spread at each fill divided by the
time-weighted mean spread of all minutes in the same calendar month. Above 1 means v1 fills at moments wider than
the month's average. The configured $0.08 times this ratio is what the config's level implies with Dukascopy's
pattern. (Checking alignment I saw one day's spreads, 12 March 2024: median $0.32.)

**Weekends.** A weekend is held if the position going into a weekend gap is nonzero. Weekend gap P&L = position ×
gap. The swap on that bar (Friday's rollover) is reported separately, as is the extra two nights of Wednesday's
triple rollover, which pay for the weekend whether or not v1 holds over it. Drawdowns: each period's deepest
drawdown on v1's bar-close equity, how much of its fall came from weekend gaps, and the deepest drawdown with
weekend gap P&L taken out (bookkeeping, not a strategy: a flat-before-the-weekend rule would also change exits and
re-entries).

### Hypotheses, what would disprove them, decisions

**H1, sessions.** If v1 lives off flow-driven trend persistence in Western hours, its gross P&L per oz-hour is
highest in London, the overlap and New York. *Disproved* if in both periods the Asian and remaining hours together
earn at least as much per oz-hour as the other three together. *Decision:* a session restriction becomes a candidate
for a later experiment (not run here) only if one session loses gross money in both periods and in at least 4 of the
6 years. Otherwise no session work.

**H2, execution.** Dukascopy's spread at v1's fills is wider than the configured $0.08, partly because fills cluster
at wide-spread times (the reopen, news). *Decision:* if net P&L with historical spreads stays positive in 2020–22
and keeps at least 80% of 2023–25's net, the cost assumption isn't the binding problem and nothing changes. If
2020–22 turns negative or 2023–25 loses more than 20%, checking IC Markets' own spreads at v1's fill times comes
before any further strategy research. Either way I report the spread at which each period breaks even.

**H3, weekends.** Holding over the weekend adds risk without reward: weekend gaps add little to net and much to the
worst losses. *Decision:* if weekend gap P&L is negative in both periods, or weekend gaps make up at least 25% of the
fall of either period's deepest drawdown, a flat-before-the-weekend exit becomes a candidate for a later experiment.
If it is positive in both periods and under 25% of both drawdowns, holding over weekends stays.

**H4, consistency.** Every attribution reconciles to v1's net to the cent. A pattern is used for a recommendation
only if it holds in both periods and in at least 4 of the 6 years.

## Results

Dollars are for v1's 1–2 oz positions. Gross is price P&L before costs and swap.

### Reconciliation

| Period | Asian | London | Overlap | New York | Remaining | Weekend gaps | Other gaps | Commission | Spread | Swap | Net = v1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020–22 | −77.78 | 54.23 | 237.20 | 31.17 | 159.74 | 122.04 | 35.97 | −62.09 | −70.96 | −43.70 | **385.81** |
| 2023–25 | 1,216.48 | 663.30 | 873.07 | 623.08 | 459.83 | 21.76 | 97.54 | −65.31 | −74.64 | −267.32 | **3,547.80** |

Both rows sum to v1's net within $10⁻¹⁰. The script also checks every bar against the engine's P&L, costs and swap,
rebuilds the swap one rollover at a time and confirms that the margin check never blocked an entry. No fill changes
the size: v1 sets 1 or 2 oz at entry and holds it to the exit.

### 1. Sessions

| Period | Session | Hours a year | v1 in market | Share of oz-hours | Gross | Gross per oz-hour | Gold's move per hour | Excess over gold | Entries | Exits | Lots traded |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020–22 | Asian | 1,914 | 23% | 34% | −78 | −0.03 | 0.01 | −0.04 | 101 | 163 | 5.07 |
| | London | 1,275 | 20% | 19% | 54 | 0.04 | −0.05 | 0.09 | 111 | 91 | 3.87 |
| | Overlap | 1,050 | 21% | 16% | 237 | 0.19 | 0.08 | 0.12 | 105 | 114 | 4.22 |
| | New York | 1,248 | 25% | 23% | 31 | 0.02 | −0.02 | 0.04 | 113 | 64 | 3.43 |
| | Remaining | 427 | 25% | 8% | 160 | 0.26 | −0.01 | **0.26** | 31 | 28 | 1.15 |
| 2023–25 | Asian | 1,913 | 28% | 34% | 1,216 | 0.39 | 0.13 | 0.26 | 138 | 153 | 5.72 |
| | London | 1,272 | 26% | 21% | 663 | 0.35 | 0.12 | 0.23 | 95 | 103 | 3.81 |
| | Overlap | 1,050 | 25% | 16% | 873 | 0.58 | −0.01 | **0.59** | 95 | 126 | 4.33 |
| | New York | 1,248 | 26% | 21% | 623 | 0.33 | 0.15 | 0.18 | 120 | 66 | 3.65 |
| | Remaining | 426 | 29% | 8% | 460 | 0.63 | 0.51 | 0.12 | 29 | 29 | 1.15 |

*Gold's move per hour* is 1 oz held through every hour of the session: gold's own drift at that time of day.
*Excess over gold* is gross per oz-hour minus gold's move per hour, from unrounded values. The highest excess
was in the remaining hours in 2020–22 and in the overlap in 2023–25.

**H1.** Per oz-hour, the Asian and remaining hours earned $0.026 against $0.073 for London, the overlap and New York
in 2020–22, but $0.434 against $0.408 in 2023–25. The rule needs both periods, so H1 isn't disproved, but it holds
only in the period that weighs less. By year the Western hours earn more per oz-hour in 4 of 6 (2020–22 and 2024).
No session loses gross money in both periods. Asian hours lose in 2020–22 only (2 of 6 years), London in 3 of 6
years but in neither period. **So no session experiment.**

**Origin vs earnings.** Trades last a median 7.1 hours (mean 14.5), so they cross sessions. The entry session's
share counts only the session occurrence the trade began in, from its entry until that session ends or trading
pauses; ending it only at the session's end gives the same totals. A later visit to the same kind of session, such
as the next day's Asian hours for an Asian entry, counts as later earnings. In 2023–25 trades earned $701 of the
$3,955 gross (18%) in the session they began in. In 2020–22 they lost $67 there and made $563 overall. Later visits
to the same kind of session added −$60 and −$37. Net by entry session:

| Entry session | Trades 2020–22 | Net 2020–22 | Trades 2023–25 | Net 2023–25 | Years with positive net |
|---|---|---|---|---|---|
| Asian | 101 | 59 | 138 | 317 | 4 of 6 |
| London | 111 | 340 | 95 | 1,236 | 5 of 6 |
| Overlap | 105 | 151 | 95 | 946 | 4 of 6 |
| New York | 113 | −146 | 120 | 669 | 4 of 6 |
| Remaining | 31 | −18 | 29 | 380 | 4 of 6 |

The script prints the full matrix of entry session × earning session. `trades.csv` has each trade's split and, in
`entry_session_first`, what it earned in the session it began in.

**Turnover and costs** follow the hours. The Asian session is the longest and carries 29–31% of the lots traded and
of the costs; the remaining hours carry 6%. Exits outnumber entries in Asian hours (163 to 101, 153 to 138), and
entries outnumber exits in New York (113 to 64, 120 to 66).

### 2. Execution

| | Fills | Oz traded | Dukascopy spread at fills: median / mean / p90 | Fill ÷ month's average | Spread cost: configured / Dukascopy | Net: configured / Dukascopy | Kept | Max drawdown: configured / Dukascopy | Break-even spread |
|---|---|---|---|---|---|---|---|---|---|
| **2020–22** | 921 | 1,774 | 0.36 / 0.42 / 0.51 | 0.99 | 71 / 368 | 386 / **88** | 23% | −17.1% / −27.1% | $0.51 |
| **2023–25** | 954 | 1,866 | 0.39 / 0.46 / 0.65 | 1.03 | 75 / 426 | 3,548 / **3,197** | 90% | −15.0% / −18.0% | $3.88 |
| 2020 | 333 | 646 | 0.39 / 0.52 / 0.74 | 1.01 | 26 / 167 | 311 / 169 | 55% | | $1.04 |
| 2021 | 302 | 574 | 0.35 / 0.35 / 0.42 | 0.98 | 23 / 100 | 19 / −58 | | | $0.15 |
| 2022 | 286 | 554 | 0.36 / 0.36 / 0.45 | 0.97 | 22 / 101 | 56 / −22 | | | $0.28 |
| 2023 | 292 | 578 | 0.33 / 0.35 / 0.39 | 1.05 | 23 / 101 | 441 / 362 | 82% | | $1.60 |
| 2024 | 335 | 644 | 0.37 / 0.39 / 0.44 | 1.02 | 26 / 126 | 607 / 507 | 84% | | $1.96 |
| 2025 | 327 | 644 | 0.58 / 0.62 / 0.78 | 1.02 | 26 / 198 | 2,501 / 2,328 | 93% | | $7.85 |

Means are weighted by lots. *Break-even spread* is the constant spread at which net is zero.

- Dukascopy's spread at v1's fills averages $0.42 and $0.46, more than five times the configured $0.08. It rose with gold's
  price: the median was $0.33–0.39 through 2024 and $0.58 in 2025.
- **On Dukascopy's quotes, v1 doesn't fill at expensive moments.** Its fills cost the month's average spread
  (ratios 0.99 and 1.03). Entries and exits cost the same (medians $0.36 and $0.37 in 2020–22, $0.39 each in 2023–25). In every session
  they cost what an average minute there costs: $0.38–0.46 against $0.39–0.45. The exception is the remaining hours
  around the reopen, the dearest at $0.53–0.54 a minute and $0.56–0.62 at v1's fills, where only 6% of the lots trade.
  With the configured level and Dukascopy's pattern, net comes to $386 and $3,546, the same as v1's. So on
  Dukascopy's quotes a flat average spread models v1's fills well. That holds for the proxy only. The quote is
  the last of each minute, not an executed price, and IC Markets' spread may widen differently at the reopen or
  around news; its fills may also slip. The broker's pattern is as unmeasured as its level.
- At Dukascopy's level, 2023–25 keeps 90% of its net. 2020–22 keeps 23%, and 2021 and 2022 turn negative.
- **At Dukascopy's spread, 2020–22's drawdown is −27.1%, past the 20% cap** the earlier studies apply. 2023–25's,
  at −18.0%, stays inside it.
- **H2 by the rule:** 2020–22 stays positive and 2023–25 keeps more than 80%, so the cost assumption isn't the
  binding problem and nothing changes. The rule only looked at net, though. 2020–22's margin is thin: its break-even
  spread is $0.51, and Dukascopy's average is $0.42. That break-even is $0.215 per side above the configured
  half-spread, which agrees with the 15 December slippage test (the journal's "about $0.22/oz per side"), done by
  re-running the engine. The same test put 2020–22 past the 20% cap from about $0.05 per side of extra cost. So
  whether 2020–22 is acceptable depends on IC Markets' real execution, which this study can't measure.

### 3. Weekends

| | Weekends | Held | v1 in market | Gap P&L | Per oz held | Gold's mean gap, all weekends | Gaps won | Worst / best | Share of net | Friday swap, held weekends | Wednesday's two weekend nights |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **2020–22** | 156 | 44 (28%) | 22% | **+122** | +1.42 | +1.54 | 70% | −13.55 / +23.35 | 32% | 7 | 10 |
| **2023–25** | 156 | 46 (29%) | 26% | **+22** | +0.24 | −0.53 | 52% | −21.84 / +29.51 | 0.6% | 40 | 74 |
| 2020 | 52 | 16 | 25% | +84 | +2.71 | +2.91 | 69% | −3.67 / +23.35 | 27% | 2 | 3 |
| 2021 | 52 | 17 | 22% | +45 | +1.36 | +1.02 | 82% | −2.42 / +13.53 | 237% | 2 | 2 |
| 2022 | 52 | 11 | 20% | −7 | −0.30 | +0.70 | 55% | −13.55 / +8.79 | −12% | 3 | 5 |
| 2023 | 51 | 10 | 22% | +30 | +1.52 | −0.38 | 60% | −8.35 / +29.51 | 7% | 6 | 21 |
| 2024 | 53 | 19 | 26% | −30 | −0.80 | +0.56 | 42% | −21.84 / +12.44 | −5% | 16 | 20 |
| 2025 | 52 | 17 | 31% | +22 | +0.64 | −1.79 | 59% | −14.62 / +16.11 | 1% | 18 | 32 |

- v1 held 28–29% of weekends, a little more than its overall time in the market (22–26%). Weekend gaps earned $122
  in 2020–22 (32% of a small net) and $22 in 2023–25 (0.6%), and were positive in 4 of 6 years. Per oz, v1's
  weekends were about gold's average weekend in 2020–22 ($1.42 against $1.54) and better in 2023–25 ($0.24 against
  −$0.53). That is plain exposure to gold's gap; there's no sign that v1 picks its weekends.
- **No large weekend loss in this sample, but the sample is small.** The worst gap v1 held was −$21.84 (2 oz, 25–27
  October 2024), against a worst single bar of −$66.64 (14 October 2025, Asian hours). None of either period's ten
  worst bars is a weekend gap. Among the 20 worst trades and the 20 worst trading days, one weekend appears (26–29
  December 2025), and its gap gained $14.77. Ninety held weekends say little about rare gaps, though. Gold's eight
  largest weekend gaps in these six years all fell on weekends v1 was flat, among them −$51.68 and −$48.28 an oz
  (9–11 May and 24–26 October 2025) and +$38.25 (13–15 March 2020). Held at 2 oz, the worst would have cost $103,
  more than v1's worst bar, and would have turned 2023–25's weekend total negative. Nothing here shows whether v1
  tends to be flat on such weekends or was lucky.
- **Drawdowns.** In 2020–22 the weekend gaps cushioned the deepest drawdown's fall by $53. Without them it would have
  been −21.7% instead of −17.1%. In 2023–25 they were flat (−$0.05).

  | | 2020–22 | 2023–25 |
  |---|---|---|
  | Deepest drawdown | −17.1%, 18 Aug 2020 → 4 Feb 2022, $260 | −15.0%, 23 Mar → 6 Oct 2023, $197 |
  | Sessions: Asian / London / Overlap / New York / Remaining | −29 / −139 / +6 / −9 / −73 | +10 / −72 / −35 / −87 / +26 |
  | Weekend gaps / other gaps | +53 / +14 | −0.05 / +8 |
  | Costs / swap | −66 / −16 | −20 / −26 |
  | Weekend gaps' share of the fall | −20% (they reduced it) | 0% |
  | Deepest drawdown without weekend gap P&L | −21.7% | −15.0% |

- **Swap, kept apart from the gaps.** Total swap was $44 and $267. Friday's rollover on weekends v1 held cost $7 and
  $40. Wednesday's triple rollover charges two nights for the weekend whether v1 holds over it or not: $10 and $74.
  In 2023–25 that cost more than the weekend gaps earned, but going flat on Fridays wouldn't avoid it.
- Trades that span a weekend carry the profit: in 2020–22, 44 of 461 trades made $985 net while the rest lost $599;
  in 2023–25, 46 of 477 made $2,309 against $1,239 for the rest. That's selection, not a weekend effect: a trade lasts
  past a weekend because its trend kept going, and the gaps themselves added only $122 and $22.
- **H3 by the rule:** the gaps were positive in both periods and under 25% of both drawdowns' falls, so holding over
  weekends stays. It is a weak pass on 44 and 46 held weekends. One gap like May 2025's, held at 2 oz, would have
  turned 2023–25's weekend total negative. Inside a drawdown it would be half of 2023–25's deepest fall ($197),
  past the 25% threshold.

### 4. Years

| Year | Asian | London | Overlap | New York | Remaining | Weekend gaps | Other gaps | Costs and swap | Net | Net at Dukascopy spread |
|---|---|---|---|---|---|---|---|---|---|---|
| 2020 | −116 | 193 | 47 | −17 | 165 | 84 | 17 | −62 | 311 | 169 |
| 2021 | 57 | −122 | 88 | 55 | −56 | 45 | 7 | −54 | 19 | −58 |
| 2022 | −18 | −17 | 103 | −7 | 52 | −7 | 12 | −61 | 56 | −22 |
| 2023 | 169 | −102 | 174 | 74 | 185 | 30 | 18 | −107 | 441 | 362 |
| 2024 | 122 | 91 | 262 | 255 | 37 | −30 | −3 | −129 | 607 | 507 |
| 2025 | 925 | 674 | 436 | 294 | 238 | 22 | 83 | −171 | 2,501 | 2,328 |

The overlap is the only session with a gain in every year. The others lose in 1–3 years: the remaining hours in
one, Asian and New York in two, London in three. Weekend gaps lose in two years. Costs and swap grow from about $60
to $171 a year as rates and gold's price raise the swap. Dukascopy's spread turns 2021 and 2022 negative and leaves
every other year positive.

## What this means

*Written after the results.*

1. **v1 is a holding strategy, not a session strategy.** Its trades begin in one session and earn in later ones, and
   in 2023–25 every session paid. No session loses consistently enough to test cutting it, and a cut would end
   trades in the middle of their trends.
2. **The overlap is the steadiest session, not clearly the best.** It is the only one profitable in all six years,
   and in 2023–25 v1's held hours beat gold's own move there by most ($0.59 per oz-hour). In 2020–22 the remaining
   hours beat gold's move by more ($0.26 against the overlap's $0.12), though on only 8% of the oz-hours. The flow
   story fits the overlap, which holds the 08:30 New York data releases and the London afternoon fix. But it leads
   in one period only, it's one session of five, and it was noticed after the fact, so no decision rests on it.
3. **Costs: the level is uncertain, and so is the broker's pattern.** On Dukascopy's quotes v1 fills at ordinary
   moments, so a flat average spread fits the proxy. Whether it fits IC Markets is untested. The configured $0.08
   is under a fifth of Dukascopy's quote. If IC Markets' real spread were near Dukascopy's, 2020–22 would have made
   only $88, with 2021–22 losing and a −27% drawdown past the 20% cap, while 2023–25 would barely change (−18%).
   The rule set beforehand judged net only; on drawdown, 2020–22 fails at the proxy's spreads.
4. **In this sample weekends were a small, positive, ordinary part of the return**, and nothing supports a weekend
   exit. Nor do 90 held weekends show that weekends are safe: gold's largest gaps fell on weekends v1 was flat, and
   one of them at 2 oz would have cost about $100.

## Recommendation

The evidence supports one follow-up: **measure IC Markets' own XAUUSD spread.** Use IC's tick history (the MT5
terminal can export it). Take its average over all trading minutes, and also its average by session and around the
reopen, since the flat-spread result holds for Dukascopy and may not carry over. Where the history reaches v1's
fills (`fills.csv` has their times), compare at those minutes as well. Compare the result with the configured
$0.08, with 2020–22's break-even of $0.51 and with the much smaller margin before 2020–22's drawdown goes past the
20% cap (about $0.05 per side of extra cost in the 15 December test). Quotes don't show slippage, so in the end only real fills (a demo or small live account, yours to run) verify
execution. This is a check of the broker, not a strategy experiment. It decides whether `spread_per_lot: 4.0`
stands. Nothing here supports a session restriction or a weekend exit.

## Limitations

- Dukascopy is not IC Markets. The spread used is the last quote in the fill's minute, not an executed price, so it
  includes no slippage, requotes or depth. Its level probably differs from a raw-spread account's.
- Session edges are conventions (local business hours). Other choices would move hours between neighbouring
  sessions, mostly Asian vs London and New York vs remaining.
- The sample is six years, about 940 trades and 90 held weekends. Yearly session figures are noisy, 2025's prices
  dominate 2023–25's dollars, and the weekend tail is barely sampled.
- The weekend counterfactual removes only the gap P&L. A real Friday exit would also change exits, re-entries,
  costs and swap.
- The one trade still open at the end of 2020–22 (entered 30 December 2022, New York hours) is marked to market, as
  in the engine.

## Reproduction

- **Inputs.** v1 stamp `src/quantlab/configs/research/trend_based_gates_v1.yaml`, at commit `c48c566`; the engine,
  strategy and pipeline were last changed in `414247d`.
  - Run details: config `fa59ab3aa307`, 5m and 15m data `70519237b93a` to 2025-12-31 22:00 UTC, calendar and rates
    `ab886828771b`.
  - Dukascopy 1m bid/ask: `data/dukascopy_1m/XAUUSD`, 2,127,770 minutes from 2020-01-01 to 2025-12-31, fingerprint
    `f7928c7d3bf5`. No 2019 or 2026 file is read.
- **Run.** Use the script below with the repo's venv (`python sessions.py`, about two minutes). `REPO` at its top is the
  repo's path, shown here as `<repo>`. The script prints every table in this report, asserts the reconciliations
  and rewrites five files in `raw/`:
  - `session_attribution_buckets.csv`: per period and per year, each session and gap type with its hours, time in the
    market, oz-hours, gross, gold's move, entries, exits, lots, costs and spreads.
  - `session_attribution_execution.csv`: the execution table.
  - `session_attribution_fills.csv`: every fill, with its time, session, kind and trade, oz before and after, mid, the
    Dukascopy spread and the month's average spread, commission, and the spread cost both ways.
  - `session_attribution_trades.csv`: every trade, with entry and exit times and sessions, gross split by session and
    gap, the gross earned in the session it began in (`entry_session_first`), costs, swap, weekends held, and net
    both ways.
  - `session_attribution_weekends.csv`: every weekend, with the last bar before it and the first after, oz held,
    gold's gap, gap P&L and the swap on the reopening bar.

```python
"""Session, execution-cost and weekend attribution of frozen v1. Tuning periods only (2020-22, 2023-25).

Rearranges v1's own bar-by-bar backtest (no re-simulation) and Dukascopy's 1m bid/ask. Writes
reports/research/raw/session_attribution_*.csv and prints the tables in
reports/research/session_attribution.md. Run with the repo's venv, from anywhere: python sessions.py
"""
import datetime as dt
import glob
import hashlib
import os
import sys
import warnings

import numpy as np
import pandas as pd

REPO = "<repo>"
os.chdir(REPO)
sys.path.insert(0, REPO + "/src")

from quantlab import rnd  # noqa: E402
from quantlab.engine.metrics import max_drawdown_percent  # noqa: E402
from quantlab.engine.swap import NEW_YORK, ROLLOVER, TRIPLE_DAY, load_fed_funds  # noqa: E402
from quantlab.paths import FED_FUNDS  # noqa: E402
from quantlab.pipeline import backtest_config, prepare_periods, run_config_periods  # noqa: E402

V1 = "src/quantlab/configs/research/trend_based_gates_v1.yaml"
OUT = "reports/research/raw/session_attribution_"
SESSIONS = ["Asian", "London", "Overlap", "New York", "Remaining"]
GAPS = ["Weekend gap", "Other gap"]
FIVE = pd.Timedelta("5min")
H = 5 / 60  # hours a bar
FIRST, LAST = dt.date(2020, 1, 1), dt.date(2025, 12, 31)  # tuning years only: no holdout file is read


def session_of(start: pd.DatetimeIndex) -> np.ndarray:
    """Session of bars starting at `start` (UTC), on each date's local clocks (see the report)."""
    lh = start.tz_convert("Europe/London").hour.to_numpy()
    nh = start.tz_convert("America/New_York").hour.to_numpy()
    th = start.tz_convert("Asia/Tokyo").hour.to_numpy()
    ldn, ny, asia = (lh >= 8) & (lh < 17), (nh >= 8) & (nh < 17), (th >= 9) & (th < 18)
    return np.select([ldn & ny, ldn, ny, asia], ["Overlap", "London", "New York", "Asian"], "Remaining")


def has_saturday(a: pd.Timestamp, b: pd.Timestamp) -> bool:
    """Does the pause (a, b) overlap a Saturday (UTC)?"""
    d = a.normalize()
    while d < b:
        if d.weekday() == 5:
            return True
        d += pd.Timedelta("1D")
    return False


def load_days(root: str, cols: list[str]) -> pd.DataFrame:
    files = [f for f in sorted(glob.glob(f"{root}/XAUUSD/*/*.parquet"))
             if FIRST <= dt.date.fromisoformat(os.path.basename(f)[:10]) <= LAST]
    d = pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True)
    return d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def swap_by_rollover(idx: pd.DatetimeIndex, c: np.ndarray, h: np.ndarray, over: float) -> pd.DataFrame:
    """engine/swap.py's charge, one row per rollover, so the weekend's two extra Wednesday nights can be split off."""
    rates = load_fed_funds(FED_FUNDS)
    first, last = idx[0].tz_convert(NEW_YORK).date(), idx[-1].tz_convert(NEW_YORK).date()
    days = [d.date() for d in pd.date_range(first, last, freq="B")]
    rolls = pd.DatetimeIndex([pd.Timestamp(dt.datetime.combine(d, ROLLOVER), tz=NEW_YORK) for d in days]).tz_convert("UTC")
    keep = (rolls >= idx[0]) & (rolls < idx[-1])
    days, rolls = [d for d, k in zip(days, keep) if k], rolls[keep]
    rate = rates.reindex(pd.DatetimeIndex([pd.Timestamp(d) for d in days]), method="ffill").to_numpy()
    t = idx.searchsorted(rolls, side="right")
    per_night = h[t] * c[t - 1] * (rate + over) / 100.0 / 360.0
    wd = np.array([d.weekday() for d in days])
    nights = np.where(wd == TRIPLE_DAY, 3, 1)
    return pd.DataFrame({"bar": t, "weekday": wd, "charge": per_night * nights,
                         "weekend_part": np.where(wd == TRIPLE_DAY, 2 * per_night, 0.0)})


def attribute(name, df, close, open_, m1, cfg, bt):
    idx = pd.DatetimeIndex(df.index)
    n = len(idx)
    u = df["contract_units"].to_numpy()
    h = np.r_[0.0, u[:-1]]  # oz held into each bar
    c, o = close.reindex(idx).to_numpy(), open_.reindex(idx).to_numpy()
    assert not (np.isnan(c).any() or np.isnan(o).any())
    cp = np.r_[c[0], c[:-1]]
    gap = (idx.to_series().diff() > FIVE).to_numpy()
    kind = np.full(n, "", dtype=object)
    for i in np.flatnonzero(gap):
        kind[i] = GAPS[0] if has_saturday(idx[i - 1], idx[i]) else GAPS[1]
    sess = session_of(idx - FIVE)
    run = np.cumsum(np.r_[True, sess[1:] != sess[:-1]] | gap)  # one id per uninterrupted session occurrence

    move = c - cp
    gap_move = np.where(gap, o - cp, 0.0)
    gross, gap_pnl = h * move, h * gap_move
    sess_pnl = gross - gap_pnl

    du = u - h
    lots = np.abs(du) / bt.contract_size_per_lot
    commission, spread_cfg = lots * bt.fee_per_lot, lots * bt.spread_per_lot
    swap = df["swap"].to_numpy()
    assert np.allclose(commission + spread_cfg, df["costs"].to_numpy(), atol=1e-9)
    assert np.allclose(gross - commission - spread_cfg - swap, df["pnl"].to_numpy(), atol=1e-9)

    rolls = swap_by_rollover(idx, c, h, float(cfg["costs"]["swap"]["long_over_fed_funds"]))
    rep = np.zeros(n)
    np.add.at(rep, rolls["bar"].to_numpy(), rolls["charge"].to_numpy())
    assert np.allclose(rep, swap, atol=1e-9)

    # Fills: Dukascopy's last quote inside the filling bar (normally minute T-1m, the fill's own mid).
    fi = np.flatnonzero(du != 0)
    q = pd.DataFrame({"q": idx[fi] - pd.Timedelta("1min"), "i": fi})
    m = pd.merge_asof(q, m1.rename(columns={"ts": "q"}), on="q", direction="backward", tolerance=pd.Timedelta("4min"))
    assert m["spread_close"].notna().all() and np.allclose(m["close"].to_numpy(), c[fi], atol=1e-9)
    spread = np.zeros(n)
    spread[fi] = m["spread_close"].to_numpy()
    spread_hist = np.abs(du) * spread / 2.0
    month_mean = m1.groupby(m1["ts"].dt.strftime("%Y-%m"))["spread_close"].mean()
    mm = np.zeros(n)
    mm[fi] = month_mean.reindex(idx[fi].strftime("%Y-%m")).to_numpy()

    entry = (h == 0) & (u != 0)
    tid_u = np.where(u != 0, np.cumsum(entry), 0)
    tid_h = np.r_[0, tid_u[:-1]]
    tid_fill = np.where(u != 0, tid_u, tid_h)
    fkind = np.select([h == 0, u == 0, np.abs(u) > np.abs(h)], ["entry", "exit", "add"], "reduce")

    bars = pd.DataFrame({
        "ts": idx, "year": idx.year, "session": sess, "run": run, "gap": kind, "h": h, "u": u, "fill": du != 0,
        "fill_kind": fkind, "trade_h": tid_h, "trade_fill": tid_fill, "move": move, "gap_move": gap_move,
        "gross": gross, "gap_pnl": gap_pnl, "sess_pnl": sess_pnl, "lots": lots, "commission": commission,
        "spread_cfg": spread_cfg, "spread_hist": spread_hist, "spread": spread, "month_mean": mm, "swap": swap,
        "pnl": df["pnl"].to_numpy(), "equity": df["equity"].to_numpy(), "close": c,
    })
    bars["period"] = name
    return bars, rolls.assign(period=name, year=idx[rolls["bar"].to_numpy()].year)


def bucket_table(b: pd.DataFrame, m1: pd.DataFrame, by: str) -> pd.DataFrame:
    """Per `by` (year or period) x bucket: time, exposure, gross, gold's own move, fills and costs."""
    rows = []
    typical = m1.groupby([m1[by], m1["session"]])["spread_close"].mean()
    for key, g in b.groupby(by):
        for s in SESSIONS:
            x = g[g.session == s]
            f = x[x.fill]
            rows.append({by: key, "bucket": s, "hours": len(x) * H, "in_market": (x.h != 0).mean(),
                         "oz_hours": x.h.abs().sum() * H, "gross": x.sess_pnl.sum(),
                         "gold_per_oz": (x.move - x.gap_move).sum(),
                         "entries": (f.fill_kind == "entry").sum(), "exits": (f.fill_kind == "exit").sum(),
                         "resizes": f.fill_kind.isin(["add", "reduce"]).sum(), "lots": f.lots.sum(),
                         "commission": f.commission.sum(), "spread_cfg": f.spread_cfg.sum(),
                         "spread_hist": f.spread_hist.sum(), "fill_spread_median": f.spread.median(),
                         "fill_spread_mean": np.average(f.spread, weights=f.lots) if len(f) else np.nan,
                         "typical_spread_mean": typical.get((key, s), np.nan)})
        for k in GAPS:
            x = g[g.gap == k]
            rows.append({by: key, "bucket": k, "hours": 0.0, "in_market": (x.h != 0).mean(),
                         "oz_hours": 0.0, "gross": x.gap_pnl.sum(), "gold_per_oz": x.gap_move.sum(),
                         "events": len(x), "events_held": int((x.h != 0).sum())})
    return pd.DataFrame(rows)


def trades_table(b: pd.DataFrame) -> pd.DataFrame:
    held = b[b.trade_h > 0]
    g = held.groupby("trade_h")
    t = pd.DataFrame({"gross": g.gross.sum(), "swap": g.swap.sum(),
                      "weekends": g.apply(lambda x: ((x.gap == GAPS[0]) & (x.h != 0)).sum(), include_groups=False),
                      "max_oz": g.h.max()})
    for s in SESSIONS:
        t[s] = held[held.session == s].groupby("trade_h").sess_pnl.sum()
    for k in GAPS:
        t[k] = held[held.gap == k].groupby("trade_h").gap_pnl.sum()
    fills = b[b.fill].groupby("trade_fill")
    t["commission"], t["spread_cfg"], t["spread_hist"] = fills.commission.sum(), fills.spread_cfg.sum(), fills.spread_hist.sum()
    ent = b[b.fill & (b.fill_kind == "entry")].set_index("trade_fill")
    ext = b[b.fill & (b.fill_kind == "exit")].set_index("trade_fill")
    t["entry_ts"], t["entry_session"] = ent.ts, ent.session
    t["exit_ts"], t["exit_session"] = ext.ts, ext.session
    # Gross earned in the session occurrence the entry fill belongs to, before that session first ends or pauses.
    first = held[held.run.to_numpy() == ent.run.reindex(held.trade_h.to_numpy()).to_numpy()]
    t["entry_session_first"] = first.groupby("trade_h").sess_pnl.sum()
    t = t.fillna({c: 0.0 for c in SESSIONS + GAPS + ["entry_session_first"]})
    t["net"] = t.gross - t.commission - t.spread_cfg - t.swap
    t["net_hist"] = t.gross - t.commission - t.spread_hist - t.swap
    t["period"] = b.period.iloc[0]
    return t.reset_index(names="trade")


def drawdown(b: pd.DataFrame) -> dict:
    eq = pd.Series(b.equity.to_numpy(), index=b.ts)
    dd = eq / eq.cummax() - 1
    tr = int(np.argmin(dd.to_numpy()))
    pk = int(np.argmax(eq.to_numpy()[: tr + 1]))
    ep = b.iloc[pk + 1: tr + 1]
    wk = np.where(b.gap == GAPS[0], b.gap_pnl, 0.0)
    out = {"max_dd_pct": max_drawdown_percent(eq), "peak": eq.index[pk], "trough": eq.index[tr],
           "fall": eq.iloc[pk] - eq.iloc[tr],
           "max_dd_pct_without_weekend_gaps": max_drawdown_percent(eq - np.cumsum(wk))}
    for s in SESSIONS:
        out[s] = ep.loc[ep.session == s, "sess_pnl"].sum()
    for k in GAPS:
        out[k] = ep.loc[ep.gap == k, "gap_pnl"].sum()
    out["costs"] = -(ep.commission + ep.spread_cfg).sum()
    out["swap"] = -ep.swap.sum()
    out["weekend_share_of_fall"] = -out[GAPS[0]] / out["fall"]
    assert abs(sum(out[k] for k in SESSIONS + GAPS + ["costs", "swap"]) + out["fall"]) < 1e-6
    return out


def show(title: str, df: pd.DataFrame, fmt: str = "{:,.2f}") -> None:
    print(f"\n## {title}")
    print(df.to_string(float_format=lambda v: fmt.format(v)))


def main() -> None:
    cfg = rnd._load_config(V1)
    bt = backtest_config(cfg)
    periods = rnd._tuning_periods(cfg, with_holdout=[])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        prep = prepare_periods(cfg, periods)
        runs = run_config_periods(cfg, prepared=prep)
    for w in caught:
        print("warning:", str(w.message)[:200])
    o5 = load_days("data/dukascopy_5m_ohlc", ["ts", "open", "close"]).set_index("ts")
    m1 = load_days("data/dukascopy_1m", ["ts", "close", "spread_close"])
    print(rnd._details_line(rnd._run_details(cfg, [prep])))
    h1m = hashlib.sha256(pd.util.hash_pandas_object(m1, index=False).to_numpy().tobytes()).hexdigest()[:12]
    print(f"1m bid/ask: {len(m1):,} minutes, {m1.ts.iloc[0]} to {m1.ts.iloc[-1]}, fingerprint {h1m}")
    m1["year"] = m1.ts.dt.year
    m1["session"] = session_of(pd.DatetimeIndex(m1.ts))
    m1["period"] = np.where(m1.year <= 2022, "2020-2022", "2023-2025")

    allb, allr, trades = [], [], []
    for p in prep:
        df = runs[p.name]
        assert np.allclose(p.prices.reindex(df.index).to_numpy(), o5.close.reindex(df.index).to_numpy(), atol=1e-9)
        b, r = attribute(p.name, df, p.prices, o5.open, m1, cfg, bt)
        net = df["equity"].iloc[-1] - bt.initial_capital
        parts = b.sess_pnl.sum() + b.gap_pnl.sum() - b.commission.sum() - b.spread_cfg.sum() - b.swap.sum()
        print(f"{p.name}: v1 net {net:,.2f}  attribution {parts:,.2f}  diff {net - parts:.2e}")
        assert round(net, 2) == round(parts, 2)
        allb.append(b), allr.append(r), trades.append(trades_table(b))
    b, r, t = pd.concat(allb, ignore_index=True), pd.concat(allr, ignore_index=True), pd.concat(trades, ignore_index=True)
    assert np.allclose(t.groupby("period").net.sum().to_numpy(),
                       [runs[p.name]["equity"].iloc[-1] - bt.initial_capital for p in prep])

    # 1. Reconciliation and sessions, per period and per year.
    per = bucket_table(b, m1, "period")
    yr = bucket_table(b, m1, "year")
    yr["period"] = np.where(yr.year <= 2022, "2020-2022", "2023-2025")
    summ = b.groupby("period").agg(gross=("gross", "sum"), commission=("commission", "sum"),
                                   spread_cfg=("spread_cfg", "sum"), swap=("swap", "sum"),
                                   spread_hist=("spread_hist", "sum"))
    summ["net"] = summ.gross - summ.commission - summ.spread_cfg - summ.swap
    recon = per.pivot(index="period", columns="bucket", values="gross")[SESSIONS + GAPS]
    recon = recon.join(-summ[["commission", "spread_cfg", "swap"]]).assign(net=summ.net)
    show("Reconciliation: gross by bucket, costs and swap ($), sums to v1's net", recon)

    s = per[per.bucket.isin(SESSIONS)].set_index(["period", "bucket"])
    view = pd.DataFrame({"hours/yr": s.hours / 3, "in_mkt%": 100 * s.in_market, "oz_h_share%": 100 * s.oz_hours / s.groupby(level=0).oz_hours.transform("sum"),
                         "gross": s.gross, "gross_share%": 100 * s.gross / s.groupby(level=0).gross.transform("sum"),
                         "$/oz_h": s.gross / s.oz_hours, "gold$/h": s.gold_per_oz / s.hours,
                         "excess$/oz_h": s.gross / s.oz_hours - s.gold_per_oz / s.hours, "entries": s.entries, "exits": s.exits, "resizes": s.resizes, "lots": s.lots,
                         "cost_cfg": s.commission + s.spread_cfg, "spread_hist": s.spread_hist})
    show("Sessions", view)
    for period, g in view.groupby(level=0):
        print(f"Excess over gold's move, {period}, highest first:",
              ", ".join(f"{k} {v:.3f}" for k, v in g.droplevel(0)["excess$/oz_h"].sort_values(ascending=False).items()))
    for period, g in s.groupby(level=0):
        g = g.droplevel(0)
        west, east = g.loc[["London", "Overlap", "New York"]], g.loc[["Asian", "Remaining"]]
        print(f"H1 {period}: Asian+Remaining {east.gross.sum() / east.oz_hours.sum():.4f} $/oz-h,"
              f" London+Overlap+NY {west.gross.sum() / west.oz_hours.sum():.4f} $/oz-h")
    side = np.where(yr.bucket.isin(["Asian", "Remaining"]), "Asian+Remaining", "London+Overlap+NY")
    hy = yr[yr.bucket.isin(SESSIONS)].groupby(["year", side[yr.bucket.isin(SESSIONS)]])[["gross", "oz_hours"]].sum()
    show("H1 by year: gross $ per oz-hour", (hy.gross / hy.oz_hours).unstack(), "{:.3f}")
    gy = yr.pivot(index="year", columns="bucket", values="gross")[SESSIONS + GAPS]
    show("Gross by year and bucket ($)", gy)
    print("Years with negative gross per session:", (gy[SESSIONS] < 0).sum().to_dict())

    # 2. Origin vs earnings.
    for period, g in t.groupby("period"):
        mat = g.groupby("entry_session")[SESSIONS + GAPS].sum().reindex(SESSIONS)
        mat["trades"] = g.groupby("entry_session").size()
        mat["gross"] = g.groupby("entry_session").gross.sum()
        mat["net"] = g.groupby("entry_session").net.sum()
        show(f"Origin (entry session) x earning bucket, gross $, {period}", mat)
        own, first = sum(mat.loc[s, s] for s in SESSIONS), g.entry_session_first.sum()
        print(f"Earned in the entry session's first occurrence: {first:,.2f}; in its later occurrences:"
              f" {own - first:,.2f}; of {mat.gross.sum():,.2f} gross")
    show("Net by entry session and entry year ($)",
         t.pivot_table(index=t.entry_ts.dt.year, columns="entry_session", values="net", aggfunc="sum")[SESSIONS], "{:,.0f}")
    hold =(t.exit_ts - t.entry_ts).dt.total_seconds() / 3600
    print("\nHolding time (h): median", round(hold.median(), 1), " mean", round(hold.mean(), 1),
          " trades open at period end:", t.loc[t.exit_ts.isna(), ["period", "entry_ts"]].to_dict("records"))

    # 3. Execution.
    f = b[b.fill].copy()
    f["ratio"] = f.spread / f.month_mean
    rows = []
    for key, g in list(f.groupby("period")) + list(f.groupby("year")):
        net = b[(b.period == key) | (b.year == key)].pipe(lambda x: x.gross.sum() - x.commission.sum() - x.spread_cfg.sum() - x.swap.sum())
        oz = (g.lots * bt.contract_size_per_lot).sum()
        cfg_s, hist_s = g.spread_cfg.sum(), g.spread_hist.sum()
        pattern = (g.lots * bt.contract_size_per_lot * (2 * bt.spread_per_lot / bt.contract_size_per_lot) * g.ratio / 2).sum()
        rows.append({"key": key, "fills": len(g), "oz": oz, "spread_median": g.spread.median(),
                     "spread_mean_oz": np.average(g.spread, weights=g.lots), "spread_p90": g.spread.quantile(0.9),
                     "ratio_mean_oz": np.average(g.ratio, weights=g.lots), "spread_cfg": cfg_s, "spread_hist": hist_s,
                     "net": net, "net_hist": net + cfg_s - hist_s, "kept%": 100 * (net + cfg_s - hist_s) / net,
                     "net_cfg_level_duk_pattern": net + cfg_s - pattern,
                     "breakeven_spread": 2 * (net + cfg_s) / oz, "breakeven_x_hist": (net + cfg_s) / hist_s})
    ex = pd.DataFrame(rows).set_index("key")
    for p in b.period.unique():
        x = b[b.period == p]
        ex.loc[p, "max_dd_pct"] = max_drawdown_percent(pd.Series(x.equity.to_numpy()))
        ex.loc[p, "max_dd_pct_hist"] = max_drawdown_percent(pd.Series((x.equity + (x.spread_cfg - x.spread_hist).cumsum()).to_numpy()))
    show("Execution: configured vs Dukascopy spread at v1's fills", ex)
    show("Spread at fills by kind (median $)", f.pivot_table(index="period", columns="fill_kind", values="spread", aggfunc="median"))
    show("Spread at fills vs all minutes, by session (mean $, lot-weighted at fills)",
         s[["fill_spread_mean", "typical_spread_mean", "spread_hist", "lots"]])

    # 4. Weekends.
    wk = b[b.gap == GAPS[0]].copy()
    rows = []
    for key, g in list(wk.groupby("period")) + list(wk.groupby("year")):
        held = g[g.h != 0]
        rr = r[(r.period == key) | (r.year == key)]
        sel = (b.period == key) | (b.year == key)
        net = b[sel].pipe(lambda x: x.gross.sum() - x.commission.sum() - x.spread_cfg.sum() - x.swap.sum())
        rows.append({"key": key, "weekends": len(g), "held": len(held), "held%": 100 * len(held) / len(g),
                     "in_mkt%": 100 * (b[sel].h != 0).mean(), "gap_pnl": held.gap_pnl.sum(),
                     "per_oz_held": held.gap_pnl.sum() / held.h.sum(), "gold_per_oz_all": g.gap_move.mean(),
                     "gold_per_oz_held": held.gap_move.mean(), "up%": 100 * (held.gap_pnl > 0).mean(),
                     "worst": held.gap_pnl.min(), "best": held.gap_pnl.max(), "gold_worst_all": g.gap_move.min(),
                     "fri_swap_held": rr.loc[rr.weekday == 4, "charge"].sum(), "wed_weekend_swap": rr.weekend_part.sum(),
                     "swap_total": rr.charge.sum(), "net": net, "gap_share_of_net%": 100 * held.gap_pnl.sum() / net})
    show("Weekends", pd.DataFrame(rows).set_index("key"))

    dd = pd.DataFrame({p: drawdown(b[b.period == p].reset_index(drop=True)) for p in b.period.unique()})
    show("Deepest drawdown and what made its fall ($)", dd, "{}")

    worst = b.sort_values("pnl").groupby("period").head(10)
    worst = worst.assign(what=np.where(worst.gap != "", worst.gap, worst.session))
    show("Ten worst bars per period (net $)", worst[["period", "ts", "what", "h", "pnl"]].set_index("ts"))
    day = (b.ts.dt.tz_convert(NEW_YORK) + pd.Timedelta("7h")).dt.date  # trading day from 17:00 New York
    daily = b.assign(day=day, wk=np.where(b.gap == GAPS[0], b.gap_pnl, 0.0)).groupby(["period", "day"]).agg(pnl=("pnl", "sum"), weekend_gap=("wk", "sum"))
    wd = daily.sort_values("pnl").groupby(level=0).head(10)
    show("Ten worst trading days per period ($)", wd)
    wt = t.sort_values("net").groupby("period").head(10)
    show("Ten worst trades per period ($)", wt[["period", "entry_ts", "exit_ts", "max_oz", "weekends", "Weekend gap", "net"]])
    print("\nTrades held over >=1 weekend:", t.groupby("period").apply(lambda g: f"{(g.weekends > 0).sum()} of {len(g)}, net {g.loc[g.weekends > 0, 'net'].sum():,.0f} vs {g.loc[g.weekends == 0, 'net'].sum():,.0f}", include_groups=False).to_dict())

    # CSVs.
    pd.concat([per.rename(columns={"period": "key"}), yr.drop(columns="period").rename(columns={"year": "key"})]).to_csv(OUT + "buckets.csv", index=False, float_format="%.6g")
    t.to_csv(OUT + "trades.csv", index=False, float_format="%.6g")
    f[["ts", "period", "session", "fill_kind", "trade_fill", "h", "u", "close", "spread", "month_mean",
       "commission", "spread_cfg", "spread_hist"]].rename(columns={"trade_fill": "trade", "h": "oz_before", "u": "oz_after", "close": "mid"}).to_csv(OUT + "fills.csv", index=False, float_format="%.6g")
    wk[["ts", "period", "h", "gap_move", "gap_pnl", "swap"]].assign(before=b.ts.shift(1)[wk.index]).rename(
        columns={"ts": "after", "h": "oz_held", "gap_move": "gold_gap", "swap": "swap_on_bar"})[
        ["period", "before", "after", "oz_held", "gold_gap", "gap_pnl", "swap_on_bar"]].to_csv(OUT + "weekends.csv", index=False, float_format="%.6g")
    ex.to_csv(OUT + "execution.csv", float_format="%.6g")


if __name__ == "__main__":
    main()
```
