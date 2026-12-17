# Quantlab – Trading Strategy R&D

Quantlab tests trading strategies through a research CLI and a browser-based Explorer.
Both use the same backtest engine. The current strategy follows trends in gold (XAUUSD)
on 5-minute bars, with configurable filters, position sizing and exits.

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

[Gate definitions](GATES.md) · [Research journal](JOURNAL.md) · [Agent instructions](AGENTS.md)

## Quick Start

### Setup

Use Python 3.12+ and run commands from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate          # PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"  # Use ".[dev,fast]" for Numba acceleration
```

### Explorer

```bash
quantlab-ui --port 8080
```

Open [localhost:8080](http://localhost:8080) to browse and compare saved reports.
You only need to [download price data](#data) to run new backtests.

### CLI R&D loop

Tune on **2020–22 and 2023–25**, giving more weight to 2023–25. The CLI skips the
**2019 and 2026 holdouts** by default. Reserve `--with-holdout NAME` for a final check
of a frozen candidate and record the run in [JOURNAL.md](JOURNAL.md).

```bash
# Score the working strategy and compare it with a baseline
quantlab-rnd run --config src/quantlab/configs/research/current.yaml
quantlab-rnd run --config src/quantlab/configs/research/current.yaml --baseline ma_crossover

# Attribute drawdowns to trading P&L, commission, spread and swap
quantlab-rnd drawdown --config src/quantlab/configs/research/current.yaml --top 3 --format text

# Compare a variant over both runs' worst drawdown windows
quantlab-rnd drawdown --config src/quantlab/configs/research/current.yaml --set pipeline.1.params.min_closes=23 --top 1 --format text

# Test nearby v1 settings at normal and stressed spreads
quantlab-rnd sweep --sweep src/quantlab/configs/sweeps/v1_neighbourhood.yaml --format text
```

The CLI returns JSON by default. Use `--format text` for a summary. For custom sweeps, see
`quantlab-rnd sweep --help` and the [v1 example](src/quantlab/configs/sweeps/v1_neighbourhood.yaml).
Record results and decisions in the research journal.

## Configuration

Edit [current.yaml](src/quantlab/configs/research/current.yaml) for research. The other
YAML files in [configs/research](src/quantlab/configs/research/) are frozen versions.

- `pipeline` applies [gates](GATES.md) in order. The current strategy trades 1 or 2 oz from a $1,000 starting balance.
- `periods` sets the evaluation dates and a 21-day indicator warm-up. Trading starts after warm-up.
- `costs` sets round-trip commission at $7 per lot and spread at 8 cents/oz.
  Overnight financing uses the annual fed funds rate plus 1.10 percentage points.
- `roots` points to the 5m and 15m OHLC folders relative to the repository root.

Decisions at a bar's close fill at the next bar's closing mid price, with no extra slippage.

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

For a full Explorer run, download from 2019-01-01 through the latest available day.
Backtests read 5m and 15m midpoint OHLC bars. The loader rejects invalid bars and
warns about missing weekdays and intraday gaps, which can include market closures.

## Reports

**Compare** overlays two saved equity curves and pairs their yearly bars. Each curve
shows its own sample times. **Run backtest** refreshes only the first strategy and
includes holdouts. Purple stripes mark holdouts, which stay out of scoring.

- **Equity** shows period metrics and interactive curves. Drawdowns use the full equity series.
- **Trades** breaks down returns by holding duration and entry month, with each period's largest gains and losses.
- **Robustness** compares independent yearly runs, shows monthly contributions to each year's return and checks how much profit depends on the biggest gains.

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
├── engine/          Execution, accounting, metrics and trades
├── pipeline.py      Shared backtest pipeline
├── baselines.py     Reference strategies
├── rnd.py           Research CLI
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

The [golden regression](tests/regression/README.md) compares positions and equity bar by bar.
It needs local XAUUSD 5m and 15m data for 24 July–9 August 2024.

## Repo history
- **February 2026:** GPT-5.2 + OpenClaw (its research is in `archive/2026-02/`)
- **November 2026:** Opus 5.5 + Claude Code (see [JOURNAL.md](JOURNAL.md))
- **December 2026:** Astra 6.3 + Codex joined the project
