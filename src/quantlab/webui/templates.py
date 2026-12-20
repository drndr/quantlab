"""Render the Explorer from saved reports without running a strategy."""

import json
from datetime import datetime
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from string import Template
from urllib.parse import quote

import yaml

from ..configs.schema import validate_config_file
from ..periods import build_periods, holdout_names
from ..pipeline import backtest_config, cost_lines
from ..reporting.generate_equity_report import report_hash
from ..reporting.report_common import ALL_YEARS, asset, costs_html
from .config import StrategyInfo, get_strategies, performance_periods
from .runner import get_report_path

HERE = Path(__file__).parent


class _PerformanceTable(HTMLParser):
    """Read the named columns shared by the standalone performance and yearly reports."""

    def __init__(self, periods: set[str]):
        super().__init__()
        self.periods = periods
        self.headers = []
        self.rows = []
        self.in_table = False
        self.cells = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.in_table = dict(attrs).get("id") == "perf-table"
        elif self.in_table and tag == "tr":
            self.cells = []

    def handle_data(self, data):
        if self.in_table and data.strip():
            self.cells.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "table":
            self.in_table = False
        elif self.in_table and tag == "tr" and self.cells:
            if not self.headers:
                self.headers = self.cells
            elif len(self.cells) == len(self.headers):
                row = dict(zip(self.headers, self.cells))
                if row.get("Period") in self.periods and "PnL" in row:
                    self.rows.append(row)


def _snapshot(path: Path | None, cfg: dict, *, yearly: bool = False) -> list[dict]:
    if path is None:
        return []
    holdouts = set(holdout_names(cfg))
    periods = build_periods(cfg) if yearly else performance_periods(cfg)
    years = {name: (start.year, end.year) for name, start, end in periods}
    table = _PerformanceTable(set(years))
    try:
        # Stop after the summary, before the embedded chart images.
        with path.open(encoding="utf-8") as report:
            for line in report:
                table.feed(line)
                if table.headers and not table.in_table:
                    break
            table.close()  # Flush buffered markup on short reports with inline CSS.
    except (OSError, UnicodeError):
        return []
    for row in table.rows:
        row["startYear"], row["endYear"] = years[row["Period"]]
        row["holdout"] = row["Period"] in holdouts
        row["continuous"] = row["Period"] == ALL_YEARS
    return sorted(table.rows, key=lambda row: (not row["continuous"], row["startYear"]))


def _saved_curves(report: Path, rows: list[dict]) -> dict:
    """Old or replaced reports can still show their summary without a preview."""
    try:
        saved = json.loads(report.with_suffix(".curves.json").read_text(encoding="utf-8"))
        if saved["report"] == report_hash(report):
            curves = saved["curves"]
            return {r["Period"]: curves[r["Period"]] for r in rows if r["Period"] in curves}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {}


def _entry(info: StrategyInfo) -> tuple[str, str, str]:
    sid = escape(info.id)
    url = quote(info.id, safe="")
    label = "Current strategy" if info.id == "current" else info.name
    kind = "Baseline" if info.kind == "baseline" else "Working" if info.id == "current" else "Frozen"
    yearly = get_report_path(info.id, variant="robustness")
    trades = get_report_path(info.id, kind="trades")
    data = {}
    try:
        cfg = validate_config_file(info.config_path)
        costs = cost_lines(backtest_config(cfg))
        if info.id == "buy_and_hold":
            costs = [("None", "Gold price", "No commission, spread or overnight swap")]
        details = costs_html(costs, title="Execution costs")
        data["symbol"] = cfg["symbol"]
        data["holdouts"] = holdout_names(cfg)
        data["performance"] = _snapshot(info.report, cfg)
        data["curves"] = _saved_curves(info.report, data["performance"])
        annual = {**cfg, "periods": {**cfg["periods"], "mode": "yearly"}}
        data["years"] = _snapshot(yearly, annual, yearly=True)
    except (OSError, ValueError, TypeError, yaml.YAMLError) as exc:
        details = f'<p class="error">Cannot load {escape(info.config_path.name)}. {escape(str(exc))}</p>'
        data["invalid"] = True

    encoded = escape(json.dumps(data, separators=(",", ":")))
    option = f'<option value="{sid}" data-info="{encoded}">{escape(label)}</option>'
    settings = f'<template id="costs-{sid}">{details}</template>'
    links, modified = [], []
    for path, href, title in (
        (info.report, f"/report/{url}", "Equity"),
        (trades, f"/trades/{url}", "Trades"),
        (yearly, f"/report/{url}?variant=robustness", "Robustness"),
    ):
        if path is None:
            continue
        try:
            modified.append(path.stat().st_mtime)
        except OSError:
            continue
        links.append(
            f'<a href="{href}" target="_blank" rel="noopener">{title}'
            '<svg aria-hidden="true"><use href="#external"/></svg></a>'
        )
    if not links:
        return option, settings, ""
    updated = datetime.fromtimestamp(max(modified)).strftime("%d %b %Y, %H:%M")
    row = f"""
    <tr data-id="{sid}">
      <td><button class="pick" type="button" value="{sid}" title="Show in overview">{escape(label)}</button></td>
      <td><span class="kind {kind.lower()}">{kind}</span></td>
      <td class="updated">{updated}</td>
      <td><div class="links">{''.join(links)}</div></td>
    </tr>"""
    return option, settings, row


def render_index() -> str:
    strategies = sorted(get_strategies().values(), key=lambda s: (s.id != "current", s.kind == "baseline"))
    options, settings, rows = zip(*map(_entry, strategies))
    page = Template((HERE / "index.html").read_text(encoding="utf-8"))
    return page.substitute(
        css=asset("curve.css") + (HERE / "explorer.css").read_text(encoding="utf-8"),
        script=asset("curve.js") + (HERE / "explorer.js").read_text(encoding="utf-8"),
        options="".join(options), settings="".join(settings),
        rows="".join(rows) or '<tr><td class="empty" colspan="4">No saved reports yet. Run a backtest to create one.</td></tr>',
    )


def render_result(success: bool, output: str, report_url: str | None) -> str:
    """Preserve the existing /run response format."""
    if success:
        result = (
            '<div data-status="success"></div>'
            f'<a href="{escape(report_url or "#")}" class="result-link" target="_blank" rel="noopener">Open report</a>'
        )
    else:
        result = '<div data-status="error">Backtest failed. Check the output above.</div>'
    return f"{escape(output)}\n---RESULT---{result}"
