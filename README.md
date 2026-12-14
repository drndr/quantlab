# Quantlab - Trading Strategy R&D

Quantlab is a modular trading-strategy development and backtesting framework with a unified execution engine and a config-driven gate pipeline.
It includes a WebUI runner for HTML reports and an agent-friendly `quantlab.rnd` CLI.

## Architecture

- **Single backtest engine** — `engine/backtest.py` handles all position accounting, margin, and PnL computation
- **Composable gates** — Strategy behavior is assembled from small, testable gate classes
- **Config-as-truth** — YAML configs define the full pipeline; no hidden logic in code
- **Agent-friendly CLI** — `quantlab.rnd` outputs JSON, designed for automated R&D loops

How a run flows:

```mermaid
%%{init: {"flowchart": {"subGraphTitleMargin": {"top": 6, "bottom": 14}}}}%%
flowchart TB
    CLI["<b>Research CLI</b><br/>quantlab-rnd · rnd.py"]
    UI["<b>Explorer</b><br/>quantlab-ui · webui/"]
    CFG["<b>Config</b><br/>configs/current.yaml"]
    MD["<b>Market data</b><br/>data/ · prices · rates"]
    EV["<b>Event calendar</b><br/>data/econ_calendar/"]

    P["<b>Pipeline</b> · pipeline.py<br/>periods · warm-up<br/>time filter"]

    subgraph CORE["Simulation core"]
        S["<b>Strategy + gates</b><br/>strategies/ · GATES.md"]
        E["<b>Backtest engine</b><br/>fills · costs · swap · margin"]
        S -- positions --> E
    end

    SC["<b>Scores</b> · JSON<br/>from the research CLI"]
    R["<b>HTML reports</b><br/>from the explorer"]
    J["<b>JOURNAL.md</b><br/>results · decisions"]

    CLI & UI & CFG & MD & EV --> P
    P --> S
    E --> SC & R
    SC & R -. recorded in .-> J

    classDef base fill:transparent,stroke-width:2px
    classDef iface stroke:#3b82f6
    classDef input stroke:#94a3b8
    classDef orch stroke:#8b5cf6
    classDef core stroke:#22c55e
    classDef out stroke:#eab308
    classDef doc stroke:#14b8a6
    class CLI,UI,CFG,MD,EV,P,S,E,SC,R,J base
    class CLI,UI iface
    class CFG,MD,EV input
    class P orch
    class S,E core
    class SC,R out
    class J doc
    style CORE fill:transparent,stroke:#22c55e,stroke-width:1px,stroke-dasharray:6 4
```

`tests/` check the simulation core: unit tests plus a golden regression that compares positions and equity bar by bar.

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
│   │   └── trend_based/
│   │       └── current.yaml     # Canonical config
│   ├── reporting/               # Report generation (HTML)
│   ├── webui/                   # Browser interface
│   ├── rnd.py                   # Low-token CLI runner (agent-friendly)
│   ├── pipeline.py              # Shared run pipeline: data -> time filter -> strategy -> engine
│   └── periods.py / paths.py    # Period building, repo + data paths
├── data/                        # Datasets (not tracked) + econ_calendar and rates inputs (tracked)
├── reports/                     # Generated HTML reports (not tracked)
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
quantlab-rnd run --config src/quantlab/configs/trend_based/current.yaml

# Holdouts (2019: periods.holdout, 2026: periods.score_exclude) are not run while tuning; the WebUI shows them.
# Add --with-holdout NAME (e.g. --with-holdout 2026) only for the final check of a frozen candidate.

# Sweeps: a base config plus a grid of dotted keys (file format: quantlab-rnd sweep --help)
quantlab-rnd sweep --sweep my_sweep.yaml
```

Output records the commit, config and data fingerprints, so a number can be traced back to what produced it.

Results and decisions go into [JOURNAL.md](JOURNAL.md).

## Data Management

Datasets live in `data/` at the repo root and are not tracked by git; rebuild them with the downloader.

```bash
# Download specific period (1m candles -> 1m + 5m/15m OHLC, what the backtests read)
quantlab-download --symbols XAUUSD --start 2020-01-01 --end 2020-12-31

# Download recent data from ticks instead (1s + 5m/15m; 24 requests per day vs 2)
quantlab-download --source ticks --symbols XAUUSD XAGUSD EURUSD --days 7

# Validate integrity
python -m quantlab.data.validate
```

The time filter's event calendar (`data/econ_calendar/events.csv`, e.g. FOMC statements) is maintained by hand; see `data/econ_calendar/README.md`.
The fed funds rate for overnight swap (`data/rates/fed_funds.csv`) comes from FRED; see `data/rates/README.md`.

**Data formats** (folders under `data/`):
| Folder | Columns |
|--------|---------|
| `dukascopy_1s` | ts, bid, ask, mid, spread |
| `dukascopy_1m` | ts, open, high, low, close, bid_close, ask_close, spread_close |
| `dukascopy_5m` | ts, bid, ask, mid, spread |
| `dukascopy_5m_ohlc` | ts, open, high, low, close |
| `dukascopy_15m` | ts, bid, ask, mid, spread |
| `dukascopy_15m_ohlc` | ts, open, high, low, close |

## Strategies

- **Best Trend** (`TrendStrategyWithGates`): a moving-average crossover passed through the config's gate pipeline. [GATES.md](GATES.md) describes the signal, each gate and how to add one.
- **Baselines**: buy & hold, simple trend (MA 20/100), mean reversion (z-score).

## Configuration

`src/quantlab/configs/trend_based/current.yaml` is the canonical config. The explorer and `quantlab-rnd` both read it and reject unknown keys.

- `pipeline:` the gates, applied in list order ([GATES.md](GATES.md)).
- `costs:` IC Markets Raw Spread for XAUUSD: commission $7 per lot round turn, spread $0.08/oz, overnight swap on longs at fed funds + 1.10% a year (`swap.enabled: false` turns it off). A decision fills at the mid price at the next bar's close, with no extra slippage.
- `periods.warmup_days: 21` warms up the indicators before each period; trading starts at the period start.

Check a config: `python -m quantlab.configs.schema <file.yaml>`

## Reports

Generate reports in the explorer: pick a strategy and a report, then **Run Backtest**. Each run overwrites that strategy's files in `reports/` (not tracked by git):

```
reports/
├── baselines/
│   ├── buy_and_hold.html              Performance
│   ├── buy_and_hold_trades.html       Trade breakdown
│   ├── buy_and_hold_robustness.html   Robustness
│   ├── trend*.html                    (same three)
│   └── mean_reversion*.html           (same three)
└── trend_based/
    ├── best_trend.html
    ├── best_trend_trades.html
    └── best_trend_robustness.html
```

- **Performance**: the tuning periods and holdouts, with an equity chart each. Its run also writes the trade breakdown.
- **Robustness**: one row per year.
- Every report shows the costs it ran with. Holdouts are shown but left out of the header totals.
- Buy & hold runs without costs, so it (and "vs B&H") is gold's price; the other baselines pay the same costs as Best Trend.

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
