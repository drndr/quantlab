"""Repo paths.

    <repo>/src/quantlab/  code + configs (this file is <repo>/src/quantlab/paths.py)
    <repo>/data/          datasets (not tracked) + econ_calendar inputs
    <repo>/reports/       generated reports + decision bundles

Relative paths in configs (e.g. `data/econ_calendar/...`) are relative to <repo>.
"""

from pathlib import Path

QUANTLAB = Path(__file__).resolve().parent  # the package: <repo>/src/quantlab
WORKSPACE = QUANTLAB.parents[1]  # the repo root
DATA = WORKSPACE / "data"
REPORTS = WORKSPACE / "reports"

EVENT_CALENDAR = DATA / "econ_calendar" / "events.csv"  # time_filter events (New York time)
FED_FUNDS = DATA / "rates" / "fed_funds.csv"  # daily fed funds rate, for overnight swap

DATA_ROOTS = {
    "5m_ohlc": DATA / "dukascopy_5m_ohlc",
    "15m_ohlc": DATA / "dukascopy_15m_ohlc",
    "5m": DATA / "dukascopy_5m",
}
