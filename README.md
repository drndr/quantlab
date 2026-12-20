# Quantlab – Trading Strategy R&D

Quantlab is a modular trading-strategy development and backtesting framework with a unified execution engine and a config-driven gate pipeline.
It includes a WebUI runner for HTML reports and an agent-friendly `quantlab-rnd` CLI.

## Architecture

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
    CLI["<b>Research CLI</b><br/>scores · parameter search"]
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

[Gate definitions](GATES.md) · [Research journal](JOURNAL.md) · [Agent instructions](AGENTS.md)

## Quick Start

### Setup

Use Python 3.12+ and run commands from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate          # PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt  # Pinned versions the checks pass on
python -m pip install -e ".[dev]"  # Use ".[dev,fast]" for Numba acceleration
git config core.hooksPath .githooks  # Run ./check.sh before commits that touch code
```

[requirements.txt](requirements.txt) pins every library to the versions `./check.sh` passes on, so results
reproduce. Update it when you upgrade a dependency and the checks still pass.

### Explorer

```bash
quantlab-ui --port 8080
```

Open [localhost:8080](http://localhost:8080) to browse and compare saved reports.
You only need to [download price data](#data) to run new backtests.

### Research CLI

| Command | What it does |
|---|---|
| `run` | Scores a strategy or baseline and reports Sharpe confidence intervals |
| `sweep` | Ranks a grid or random sample, or tests nearby settings under different costs |
| `drawdown` | Breaks down peak-to-trough losses and compares variants over the same dates |
| `timing` | Splits gross P&L into exposure and timing, with optional position shifts and mirrored prices |

Change one setting in [current.yaml](src/quantlab/configs/research/current.yaml) between runs.
Compare **2020–22** and **2023–25** separately, giving more weight to 2023–25.

```bash
quantlab-rnd run --config src/quantlab/configs/research/current.yaml --format text

# Test frozen v1's neighbourhood under two cost scenarios
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v1_neighbourhood.yaml --format text
```

The CLI defaults to JSON and skips the **2019 and 2026** holdouts. Record decisions in [JOURNAL.md](JOURNAL.md).

## Configuration

Edit [current.yaml](src/quantlab/configs/research/current.yaml) for research. The other
YAML files in [configs/research](src/quantlab/configs/research/) are frozen versions. Study configs that reports
reproduce from are in [configs/studies](src/quantlab/configs/studies/). They are neither stamps nor candidates.

- `trend` sets the base crossover, and `size` (default 1) multiplies the gated position: `size: 2` trades 2 oz.
- `pipeline` applies [gates](GATES.md) in order. The current strategy trades 2 oz on every trade from a $1,000 starting balance.
- `periods` sets the evaluation dates and a 21-day indicator warm-up. Trading starts after warm-up.
- `costs` sets round-trip commission at $7 per lot and spread at 8 cents/oz.
  Overnight financing uses the annual fed funds rate plus 1.10 percentage points.
- `roots` points to the 5m and 15m OHLC folders relative to the repository root.

Decisions at a bar's close fill at the next bar's closing mid price, with no extra slippage.
Margin (1:20) is checked when a trade opens. Nothing closes an open trade for lack of margin, so a run
warns if equity falls below the margin in use: a broker would call margin there and stop out at 50%.

```bash
python -m quantlab.configs.schema src/quantlab/configs/research/current.yaml
```

## Data

The repository includes the [FOMC calendar](data/econ_calendar/README.md) and
[interest rates](data/rates/README.md). Download Dukascopy prices locally.

```bash
# Both tuning periods, including warm-up
quantlab-download --symbols XAUUSD --start 2019-12-01 --end 2025-12-31

# Download the last three complete days and check coverage
quantlab-download --symbols XAUUSD --days 3
python -m quantlab.data.validate
```

For a full Explorer run, download from 2018-12-11 (the 2019 warm-up) through the latest available day.
Backtests read 5m and 15m midpoint OHLC bars. The loader rejects invalid bars and
warns about missing weekdays and intraday gaps, which can include market closures.

For an optional second feed on Windows, sign in to IC Markets EU in MetaTrader 5 and run

```powershell
python -m pip install -e ".[mt5]"
quantlab-download --source icmarkets --symbols XAUUSD --days 7
```

Use `--start YYYY-MM-DD` for a backfill. The downloader skips today and saves available ticks
and 5m/15m midpoint bars by UTC day under `data/icmarkets_{ticks,5m_ohlc,15m_ohlc}/<server>/`.
These folders stay local. Dukascopy remains the default.

Ticks reflect the logged-in account's prices. Keep one account type per server folder so
Raw Spread and Standard quotes never mix. The current archive comes from `ICMarketsEU-Demo`.
Check its spreads against a live Raw Spread account before using them to estimate live costs.

## Reports

**Compare** overlays two saved equity curves and pairs their yearly bars. Each curve
shows its own sample times. **Run backtest** refreshes only the first strategy and
includes holdouts. Purple stripes mark holdouts, which stay out of scoring.

- **All years** runs one $1,000 account from the earliest configured start through the last available
  close. Indicators warm up once. Positions, equity and drawdown peaks carry across year boundaries.
  This view includes both holdouts and stays out of scoring and the **All tuning** trade pool.
  The separate period and yearly runs still start independently.
- **Max drawdown** shows the worst percentage decline and largest dollar loss from a prior equity peak.
  Each is measured independently at every bar close, so their dates can differ. **Longest underwater**
  counts calendar days from a peak to recovery or the final close for an unfinished decline.
- **Equity** compares each period with buy & hold, highlights the worst decline on the curve
  and lists the three deepest drawdowns from the full equity series.
- **Trades** shows each period’s trade statistics, return distribution and net P&L by holding duration.
  Expand a period to see its largest gains and losses, including execution costs.
- **Robustness** breaks each independent yearly run into monthly contributions, shows profit concentration
  and compares timing in each tuning and holdout period with 10,000 within-year position shifts.
  **Start date sensitivity** restarts the account each month with the normal warm-up and at least
  12 calendar months through the same last close. Select a metric and hover, tap or use the arrow keys
  to inspect a start. These overlapping runs include holdouts and stay out of scoring. Survival checks
  positive equity and, for leveraged runs, a margin level above 50% at every close. The engine does
  not force liquidation or test intrabar lows.
  When IC Markets demo bars are available, it also compares equity and positions across both
  feeds on the latest holdout, using identical cost settings.

### Baselines

The [baselines](src/quantlab/baselines.py) use the working config's periods and warm-up.

| Baseline | Rule | Size | Costs |
|---|---|---|---|
| Buy & hold | Buy at the second bar's close and hold for the period | ~100% of capital, unlevered | None |
| MA crossover | Long while the 5m EMA 30 is above the EMA 110 | 1 oz | Configured |
| Mean reversion | Buy one standard deviation below the 50-bar mean and exit at the mean | 1 oz | Configured |

## File Structure

```text
src/quantlab/
├── configs/         Working strategy, frozen versions and sweeps
├── data/            Download, resampling and validation
├── strategies/      Signals and gates
├── time_filter/     Event and calendar restrictions
├── engine/          Execution, margin, overnight swap (swap.py), metrics and trades
├── periods.py       Evaluation dates and holdouts
├── pipeline.py      Shared backtest pipeline
├── baselines.py     Reference strategies
├── rnd.py           Research CLI, scoring and diagnostics
├── sweep.py         Grid search, sampling and neighbourhood studies
├── reporting/       Standalone HTML reports
└── webui/           Explorer
data/                Local prices, event calendar and rates
reports/             Saved reports and raw research results
tests/               Unit and regression tests
```

## Development

```bash
./check.sh                    # All checks
./check.sh --unit-only        # Unit tests
./check.sh --regression-only  # Golden regression
```

The pre-commit hook in [.githooks](.githooks/pre-commit) runs `./check.sh` when a commit stages `src/`, `tests/`,
`check.sh`, `pyproject.toml` or the hook itself. Other commits, such as reports and the journal, skip it.

The [golden regression](tests/regression/README.md) compares positions and equity bar by bar.
It needs local XAUUSD 5m and 15m data for 24 July–9 August 2024.

## Repo history
- **February 2026:** GPT-5.2 + OpenClaw (its research is in `archive/2026-02/`)
- **November 2026:** Opus 5.5 + Claude Code (see [JOURNAL.md](JOURNAL.md))
- **December 2026:** Astra 6.3 + Codex joined the project
