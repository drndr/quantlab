# Quantlab - Trading Strategy R&D

Quantlab is a modular trading-strategy development and backtesting framework with a unified execution engine and a config-driven gate pipeline.
It includes a WebUI runner for HTML reports and an agent-friendly `quantlab.rnd` CLI.

## Architecture

- **Single backtest engine** — `engine/backtest.py` handles all position accounting, margin, and PnL computation
- **One run path** — `pipeline.py` runs each period the same way for the CLI, the explorer and the tests, so their numbers can't disagree
- **Composable gates** — Strategy behavior is assembled from small, testable gate classes
- **Config-as-truth** — YAML configs define the full pipeline; no hidden logic in code
- **Agent-friendly CLI** — `quantlab.rnd` outputs JSON, designed for automated R&D loops

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 320, "nodeSpacing": 30, "rankSpacing": 26, "subGraphTitleMargin": {"top": 8, "bottom": 14}}}}%%
flowchart TB
    MD["<b>Market data</b><br/>prices · rates · economic events"]

    subgraph STRAT["<b>Strategy config</b>"]
        direction LR
        SIG["<b>Base signal</b><br/>e.g. trend following"]
        PLUS["<b>+</b>"]
        GATES["<b>Modular gates</b><br/>filters · sizing · exits"]
        SIG ~~~ PLUS ~~~ GATES
    end

    ENG["<b>Backtest engine</b><br/>fills · costs · margin"]
    CLI["<b>Research CLI</b><br/>scores · parameter sweeps"]
    UI["<b>Explorer</b><br/>reports · visual analysis"]
    J["<b>Journal</b><br/>results · decisions · hypotheses"]

    MD --> STRAT --> ENG
    ENG --> CLI & UI
    CLI & UI --> J

    classDef base fill:transparent,stroke-width:2px
    classDef signal stroke:#8b5cf6
    classDef gate stroke:#22c55e
    classDef plus fill:transparent,stroke:transparent,font-size:20px
    classDef grey stroke:#94a3b8
    classDef out stroke:#3b82f6
    classDef doc stroke:#14b8a6
    class MD,SIG,GATES,ENG,CLI,UI,J base
    class SIG signal
    class GATES gate
    class PLUS plus
    class MD,ENG grey
    class CLI,UI out
    class J doc
    style STRAT fill:transparent,stroke:#94a3b8,stroke-width:1px,stroke-dasharray:6 4
```

In the code: `pipeline.py` runs all of this, the same way for both tools · `strategies/` holds the signals and the
gates · `engine/` fills the trades and charges the costs.

`tests/` check the signal, the gates and the engine: unit tests plus a golden regression that compares positions and equity bar by bar.

Docs: [GATES.md](GATES.md) (what each gate does) · [JOURNAL.md](JOURNAL.md) (research log: results, decisions, holdout use) · [AGENTS.md](AGENTS.md) (rules for agents working here).

## File Structure

```
<repo>/
├── src/quantlab/                # Python package (code + configs)
│   ├── engine/                  # Backtest engine + metrics + trade extraction
│   │   ├── backtest.py          # Core loop (python + optional numba)
│   │   ├── metrics.py           # Equity-curve metrics: Sharpe, max-DD, exposure
│   │   └── trades.py            # Trade log, ledger, trade stats (trade_summary)
│   ├── strategies/              # Strategy classes + gates
│   │   ├── base.py              # StrategyBase, BacktestResult, BacktestConfig
│   │   ├── buy_and_hold.py
│   │   ├── mean_reversion.py
│   │   ├── trend_following.py   # TrendStrategy, TrendStrategyWithGates
│   │   └── gates/               # Composable gate implementations
│   ├── time_filter/             # Time-blocking infra (event calendar + month blocks)
│   ├── data/                    # Data code (the datasets live in <repo>/data/)
│   │   ├── dukascopy.py         # Dukascopy download: ticks (1s/1m) or minute candles (1m)
│   │   ├── resampling.py        # 5m/15m mid + OHLC
│   │   ├── download.py          # CLI: download + resample (--source candles|ticks)
│   │   ├── loaders.py           # OHLC parquet loader used by backtests
│   │   └── validate.py          # CLI: check integrity
│   ├── configs/
│   │   ├── schema.py            # Pydantic validation for canonical config
│   │   ├── sweeps/              # Reproducible parameter studies (YAML)
│   │   └── research/
│   │       ├── current.yaml     # Editable working config
│   │       └── trend_based_gates_v1.yaml  # Frozen research stamp
│   ├── reporting/               # Report generation (HTML)
│   ├── webui/                   # Browser interface
│   ├── rnd.py                   # Low-token CLI runner (agent-friendly)
│   ├── baselines.py             # Buy & hold, MA crossover, mean reversion
│   ├── pipeline.py              # Shared run pipeline: data -> time filter -> strategy -> engine
│   └── periods.py / paths.py    # Period building, repo + data paths
├── data/                        # Datasets (not tracked) + econ_calendar and rates inputs (tracked)
├── reports/                     # Explorer HTML reports and raw CLI results
├── tests/                       # Unit tests + regression (golden series)
├── archive/2026-02/             # February's research (GPT-5.2 + OpenClaw), kept as is
├── README.md · GATES.md · JOURNAL.md · AGENTS.md (+ CLAUDE.md → AGENTS.md)
├── pyproject.toml               # Dependencies, commands, pytest config
└── check.sh                     # Unit + regression checks (one command)
```

## Quick Start

### Setup (once)
```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"     # Windows: .venv\Scripts\pip install -e ".[dev]"
                                      # add ",fast" for the numba-accelerated engine
```

Then activate the venv (`source .venv/bin/activate`, Windows: `.venv\Scripts\activate`) and run everything from the repo root.

### Explorer (web UI)
```bash
quantlab-ui --port 8080      # then open http://localhost:8080
```

### CLI R&D loop (agent-friendly)
```bash
# JSON by default; use --format text for humans.

# Single scoring run (canonical config)
quantlab-rnd run --config src/quantlab/configs/research/current.yaml

# A baseline on that config's periods and costs (buy_and_hold | ma_crossover | mean_reversion)
quantlab-rnd run --config src/quantlab/configs/research/current.yaml --baseline ma_crossover

# Deepest drawdowns per tuning period. Add --set to compare one variant on both runs' windows.
quantlab-rnd drawdown --config src/quantlab/configs/research/current.yaml --top 3 --format text
quantlab-rnd drawdown --config src/quantlab/configs/research/current.yaml --set pipeline.1.params.min_closes=23 --top 1 --format text

# Holdouts (2019: periods.holdout, 2026: periods.score_exclude) are not run while tuning; the WebUI shows them.
# Add --with-holdout NAME (e.g. --with-holdout 2026) only for the final check of a frozen candidate.

# Sweeps: a base config plus a grid of dotted keys (file format: quantlab-rnd sweep --help)
quantlab-rnd sweep --sweep my_sweep.yaml
quantlab-rnd sweep --sweep my_sweep.yaml --per-period   # add a breakdown for each top candidate

# Test settings near v1 at normal and stressed spreads (tuning periods only)
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v1_neighbourhood.yaml --format text
```

`drawdown` splits each peak-to-trough equity change into gross P&L, commission, spread and swap.
It counts trades active in that window, including positions carried in. Exposure and average units
are measured over all bar intervals. Open episodes run to the last bar for duration only.
Repeat `--set` to change several strategy or cost settings in one variant. Deltas are variant minus base.

With `--per-period`, each `topk` row includes `by_period` with return, drawdown, Sharpe and whether the
period was scored. Add `--format text` for a second table keyed by candidate number. Sweeps skip bootstrap
confidence intervals. Use `run` for those on a finalist.

Period names must be unique, and `TOTAL` is reserved. A missing scored period or empty or non-finite
equity invalidates the score. Grid and sample sweeps count invalid candidates in `skipped_invalid` and fail if none remain.

The [v1 neighbourhood sweep](src/quantlab/configs/sweeps/v1_neighbourhood.yaml) uses `step` and `radius` to test nearby values and stops on any invalid point.
Text shows the median and how many settings pass the drawdown cap per period and scenario. JSON includes every point.

Output records the commit and the fingerprints of the config, the price data and the calendar and rates, so a number can be traced back to what produced it.

Results and decisions go into [JOURNAL.md](JOURNAL.md).

## Data

`data/` is not tracked except `econ_calendar/` and `rates/`; rebuild the rest with the downloader:

```bash
quantlab-download --symbols XAUUSD --start 2020-01-01 --end 2020-12-31   # a period
quantlab-download --symbols XAUUSD --days 3                               # catch up (to yesterday)
python -m quantlab.data.validate                                           # check for missing days
```

| Folder | Contents |
|---|---|
| `dukascopy_5m_ohlc/`, `dukascopy_15m_ohlc/` | What the backtests read: open, high, low, close of the mid price; one file per symbol and day; each bar stamped at its close |
| `dukascopy_1m/` | The 1-minute bars those are built from |
| `dukascopy_raw/` | Download cache |
| `econ_calendar/`, `rates/` | The FOMC calendar (kept by hand) and the fed funds rate (from FRED); see their READMEs |

Backtests check data once per load, including the warm-up. Invalid OHLC, duplicate or off-grid closes,
disagreement between loaded 5m and 15m bars, and periods with only warm-up data stop the run.
Weekdays without bars (including possible holidays) and gaps within a session produce warnings in the
terminal. The gap check splits sessions at 18:00 New York time. It never fills missing bars.

`--source ticks` downloads tick data instead: 24 requests per day instead of 2, but it reaches today.
It also writes `dukascopy_1s/` and 5m/15m quote snapshots (`dukascopy_5m/`, `dukascopy_15m/`: bid, ask,
mid, spread), which the backtests don't read.

## Configuration

Edit [current.yaml](src/quantlab/configs/research/current.yaml) for research. The explorer and `quantlab-rnd` both read it and reject unknown keys.
The other YAML files in `configs/research/` are frozen copies with results in the header.
Save each new version as a separate stamp and pin its hash in `tests/test_research_configs.py`.

- `pipeline:` the gates, applied in list order ([GATES.md](GATES.md)).
- `costs:` IC Markets Raw Spread for XAUUSD: commission $7 per lot round turn, spread $0.08/oz, overnight swap on longs at fed funds + 1.10% a year (`swap.enabled: false` turns it off). A decision fills at the mid price at the next bar's close, with no extra slippage.
- `periods.warmup_days: 21` warms up the indicators before each period; trading starts at the period start.
- `roots.root_5m_ohlc` and `roots.root_15m_ohlc` select the backtest data folders. Relative paths start at
  the repository root. Sweeps cache different folders separately.

Check a config: `python -m quantlab.configs.schema <file.yaml>`

## Reports

The Explorer opens on the latest saved tuning period's equity curve. Hover or use the arrow
keys to inspect equity and drawdown. **Yearly return** and **Yearly DD** show all years
from the robustness report and highlight the selected period. Purple stripes mark holdouts
in the period selector and yearly charts. Holdouts stay out of tuning and scoring.
**Compare** shows two saved strategies side by side, with overlaid equity curves and paired
yearly bars. Each curve shows its own sample times. **Run backtest** runs only the first strategy.

Full reports include holdouts. To refresh them, select **Run backtest**, choose a report and confirm.
Each performance run saves a matching `*.curves.json` next to the HTML with previews for
every period. Drawdown is measured on the full equity series before sampling.

```
reports/
├── baselines/
│   ├── buy_and_hold.html                  Performance
│   ├── buy_and_hold_trades.html           Trade breakdown
│   ├── buy_and_hold_robustness.html       Robustness
│   ├── ma_crossover*.html                 (same three)
│   └── mean_reversion*.html               (same three)
└── research/
    ├── current*.html                      Working config (same three)
    ├── trend_based_gates_v1*.html         Stamped config (same three)
    └── raw/v1_neighbourhood.json          CLI sensitivity study
```

The baselines ([baselines.py](src/quantlab/baselines.py)) run on `current.yaml`'s periods and warm-up:

| Baseline | Rule | Size | Costs |
|---|---|---|---|
| Buy & hold | bought at each period's second bar (one bar after the first close, like every trade) and held | ~100% of capital, no leverage | none: it's gold's price |
| MA crossover | long while EMA 30 > EMA 110 (5m): the strategy's base signal without its gates | 1 oz | the config's |
| Mean reversion | long when the 5m close is 1 standard deviation below its 50-bar mean, flat back at the mean | 1 oz | the config's |

- **Equity** compares periods in a sortable table with interactive curves that work offline.
  Expand **Execution costs** for the assumptions.
- **Trades** shows the return distribution, holding duration and entry month. Expand a period
  for its largest gains and losses. Each performance run also writes this report.
- **Robustness** compares independent yearly runs with buy & hold. Monthly equity changes
  use each year's starting capital so they add up to its return. The concentration checks
  show how much remains after removing the biggest gains from the tuning years.
- Every report shows the costs it ran with. Holdouts are shown by period, and left out of the header totals and the pooled month and duration tables.
- The strategy reports compare with buy & hold ("vs B&H"), which is gold's price.

## Development

### Checks

```bash
./check.sh                    # unit tests + regression
./check.sh --unit-only        # fast unit tests only
./check.sh --regression-only  # golden series only
```

### Regression & parity (mandatory when refactoring execution semantics)

When touching anything that can alter signals/execution (gates, costs, time-filtering, return math, trade extraction), regress on **position + equity series**, not just headline metrics.

Golden regression (two weeks of XAUUSD, one small case per rule; see `tests/regression/README.md`):

```bash
# run regression
pytest tests/regression

# update golden (ONLY when the change is intentional)
python tests/regression/test_golden.py --update
```

Notes:
- The golden cases don't depend on `current.yaml`; tuning the strategy never touches them.
- They need local XAUUSD 5m/15m OHLC data for 24 July – 9 August 2024.
- We bias toward CLI/WebUI parity; the webapp, `quantlab.rnd` and the regression test all run through `pipeline.py`.

## Requirements
Python 3.12+. Dependencies are declared in `pyproject.toml` (extras: `dev` for pytest, `fast` for numba).

## Repo history
- **February 2026:** GPT-5.2 + OpenClaw (its research is in `archive/2026-02/`)
- **November 2026:** Opus 5.5 + Claude Code (see [JOURNAL.md](JOURNAL.md))
- **December 2026:** Astra 6.3 + Codex joined the project
