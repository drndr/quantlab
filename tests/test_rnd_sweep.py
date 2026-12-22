"""quantlab-rnd sweeps: each candidate's own data, holdouts kept closed, seeded samples, strict JSON
with run details. Needs no market data (synthetic prices)."""

from __future__ import annotations

import copy
import datetime as dt
import json
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

import quantlab.rnd as rnd
from quantlab import sweep
from quantlab.paths import WORKSPACE
from quantlab.pipeline import DataSpec, PreparedPeriod, data_spec

CFG = {
    "periods": {
        "mode": "three_block",
        "score_exclude": ["C"],
        "three_block": {
            "p1": {"name": "A", "start": "2024-01-01", "end": "2024-01-31"},
            "p2": {"name": "B", "start": "2024-02-01", "end": "2024-02-29"},
            "p3": {"name": "C", "start": "2024-03-01", "end": "2024-03-31"},
        },
    },
    "costs": {"fee_per_lot": 3.5, "spread_per_lot": 4.0},
    "trend": {"fast": 10, "slow": 30, "ma_kind": "ema"},
    "pipeline": [{"gate": "time_filter", "params": {}}],  # no time_filter block: does nothing
}


def _prices(start: dt.date, level: float) -> pd.Series:
    """Five days of waves from `start`."""
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=12 * 24 * 5, freq="5min")
    t = np.arange(len(idx))
    return pd.Series(level + 0.01 * t + 15.0 * np.sin(t / 60.0) + 4.0 * np.sin(t / 7.0), index=idx)


@pytest.fixture(autouse=True)
def loads(monkeypatch: pytest.MonkeyPatch) -> list[DataSpec]:
    """Stand-in for the data loader: different prices for each warm-up; records every load."""
    calls: list[DataSpec] = []

    def prepare(cfg: dict, periods: list | None = None, **_: object) -> list[PreparedPeriod]:
        spec = data_spec(cfg, periods)
        calls.append(spec)
        level = 2000.0 + 100.0 * spec.warmup_days
        return [PreparedPeriod(name=n, start=s, end=e, prices=_prices(s, level), context={}) for n, s, e in spec.periods]

    monkeypatch.setattr(rnd, "prepare_periods", prepare)
    return calls


def _strict_json(text: str) -> dict:
    def reject(constant: str) -> None:
        raise AssertionError(f"not strict JSON: {constant}")

    return json.loads(text, parse_constant=reject)


def _run(cfg: dict, tmp_path: Path, capsys: pytest.CaptureFixture) -> dict:
    path = tmp_path / "run.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    rnd.main(["run", "--config", str(path)])
    return _strict_json(capsys.readouterr().out)


def _sweep(tmp_path: Path, capsys: pytest.CaptureFixture, *, with_holdout: tuple[str, ...] = (),
           per_period: bool = False, **sweep: object) -> dict:
    cfg_path, sweep_path = tmp_path / "cfg.yaml", tmp_path / "sweep.yaml"
    cfg_path.write_text(yaml.safe_dump(CFG), encoding="utf-8")
    # sort_keys=False: the file keeps the grid's keys in the order written here.
    sweep_path.write_text(yaml.safe_dump({"base": str(cfg_path), **sweep}, sort_keys=False), encoding="utf-8")
    args = ["sweep", "--sweep", str(sweep_path)]
    if per_period:
        args.append("--per-period")
    if with_holdout:
        args.extend(["--with-holdout", *with_holdout])
    rnd.main(args)
    return _strict_json(capsys.readouterr().out)


def test_each_candidate_runs_on_its_own_data(loads: list[DataSpec], tmp_path: Path, capsys) -> None:
    out = _sweep(tmp_path, capsys, grid={"periods.warmup_days": [0, 5], "trend.slow": [30, 40]})
    assert [s.warmup_days for s in loads] == [0, 5]  # one load per warm-up, shared by both trend.slow values
    assert len(out["topk"]) == 4
    for row in out["topk"]:  # each candidate scores exactly as a plain run of its config
        cfg = copy.deepcopy(CFG)
        cfg["periods"]["warmup_days"], cfg["trend"]["slow"] = row["periods.warmup_days"], row["trend.slow"]
        assert row["sum_pnl"] == _run(cfg, tmp_path, capsys)["score"]["sum_pnl"]


@pytest.mark.parametrize(
    "grid",
    [
        {"periods.score_exclude": [[]]},  # unhide C
        {"periods.three_block.p3.name": ["D"]},  # rename C
        {"periods.three_block.p2.end": ["2024-03-15"]},  # stretch B into C
    ],
    ids=["unhide", "rename", "stretch"],
)
def test_a_sweep_cant_move_the_holdouts(grid: dict, loads: list[DataSpec], tmp_path: Path, capsys) -> None:
    with pytest.raises(ValueError, match="holdout C"):
        _sweep(tmp_path, capsys, grid=grid)
    assert loads == []  # nothing was loaded or run


def test_opening_a_holdout_doesnt_let_a_candidate_score_its_dates(loads: list[DataSpec], tmp_path: Path, capsys) -> None:
    # C is opened and moved to April, and B stretched over C's March dates.
    grid = {
        "periods.three_block.p2.end": ["2024-03-31"],
        "periods.three_block.p3.start": ["2024-04-01"],
        "periods.three_block.p3.end": ["2024-04-30"],
    }
    with pytest.raises(ValueError, match="would run B .* inside the holdout C"):
        _sweep(tmp_path, capsys, grid=grid, with_holdout=("C",))
    assert loads == []


def test_an_opened_holdout_runs_unscored(tmp_path: Path, capsys) -> None:
    out = _sweep(tmp_path, capsys, grid={"trend.slow": [30]}, with_holdout=("C",), per_period=True)
    full = _run(CFG, tmp_path, capsys)  # A and B only
    assert out["topk"][0]["sum_pnl"] == full["score"]["sum_pnl"]
    assert out["with_holdout"] == ["C"]
    assert [row["scored"] for row in out["topk"][0]["by_period"]] == [True, True, False]


def test_sweep_detail_matches_run_without_bootstrapping(tmp_path, capsys, monkeypatch):
    calls = []

    def bootstrap(eq):
        calls.append(len(eq))
        return {"lo": -0.5, "hi": 0.75}

    monkeypatch.setattr(rnd, "sharpe_bootstrap", bootstrap)
    run = _run(CFG, tmp_path, capsys)
    assert len(calls) == 2 and run["periods"][0]["sharpe_ci_hi"] == 0.75
    grid = {"trend.slow": [30, 40]}
    compact = _sweep(tmp_path, capsys, grid=grid)
    detail = _sweep(tmp_path, capsys, grid=grid, per_period=True)
    stats = {row["trend.slow"]: row.pop("by_period") for row in detail["topk"]}
    assert compact["topk"] == detail["topk"]
    assert stats[30] == [{k: v for k, v in p.items() if not k.startswith("sharpe_ci")}
                         for p in run["periods"][:-1]]
    rnd.main(["sweep", "--sweep", str(tmp_path / "sweep.yaml"), "--per-period", "--format", "text"])
    text = capsys.readouterr().out
    assert "pnl_percent" in text and "maxdd_percent" in text and "scored" in text
    assert len(calls) == 2


def test_missing_result_rejected_and_skipped_in_sweep(tmp_path, capsys, monkeypatch):
    run = rnd.run_config_periods

    def partial(cfg, **kw):
        frames = run(cfg, **kw)
        if cfg["trend"]["slow"] == 30:
            del frames["B"]
        return frames

    monkeypatch.setattr(rnd, "run_config_periods", partial)
    with pytest.raises(rnd.IncompleteScore, match="Expected scored periods.*B"):
        _run(CFG, tmp_path, capsys)
    out = _sweep(tmp_path, capsys, grid={"trend.slow": [30, 40]})
    assert out["skipped_invalid"] == 1
    assert [row["trend.slow"] for row in out["topk"]] == [40]
    with pytest.raises(ValueError, match="no valid candidates"):
        _sweep(tmp_path, capsys, grid={"trend.slow": [30]})


def test_roots_change_the_cache_key(loads, tmp_path, capsys):
    _sweep(tmp_path, capsys, grid={"roots.root_5m_ohlc": ["a", "b"], "trend.slow": [30, 40]})
    assert [s.root_5m.name for s in loads] == ["a", "b"]


def test_v1_neighbourhood_uses_exact_decimal_and_integer_steps():
    spec = yaml.safe_load((WORKSPACE / "src/quantlab/configs/sweeps/v1_neighbourhood.yaml").read_text(encoding="utf-8"))
    cfg = rnd._load_config(WORKSPACE / spec["base"])
    centre = {key: sweep.get_in(cfg, key) for key in spec["grid"]}
    assert sweep.expand_axes(spec["grid"], centre) == {
        "pipeline.0.params.sep_k": [0.03, 0.05, 0.07, 0.09, 0.11],
        "pipeline.1.params.min_closes": [21, 23, 25, 27, 29],
    }


def test_neighbourhood_pairs_costs_and_matches_plain_runs(loads, tmp_path, capsys):
    out = _sweep(tmp_path, capsys, kind="neighbourhood", grid={"trend.fast": {"step": 1, "radius": 1}},
                 scenarios={"stress": {"costs.spread_per_lot": 14.0}})
    assert len(loads) == 1 and [p[0] for p in loads[0].periods] == ["A", "B"]
    paired = set(range(1, 4))
    for name, spread in [("base", 4.0), ("stress", 14.0)]:
        case = out["scenarios"][name]
        assert [p["trend.fast"] for p in case["points"]] == [9, 10, 11]
        paired.intersection_update(p["i"] for p in case["points"] if p["ok"])
        cfg = copy.deepcopy(CFG)
        cfg["costs"]["spread_per_lot"] = spread
        direct = _run(cfg, tmp_path, capsys)
        assert case["summary"]["centre_pnl"] == direct["score"]["sum_pnl"]
    assert out["passed_all_scenarios"] == len(paired)


def test_neighbourhood_summary_includes_the_centre_and_over_cap_points():
    points = [
        {"sum_pnl": x + 5, "worst_maxdd": dd, "by_period": [
            {"period": "A", "pnl_percent": x, "maxdd_percent": dd},
            {"period": "B", "pnl_percent": 5, "maxdd_percent": -2},
        ]}
        for x, dd in [(-10, -20), (3, -21), (1, -3)]
    ]
    summary = sweep.summarise(points, 20)
    assert summary["passed"] == 2 and summary["count"] == 3
    assert summary["median_pnl"] == 6 and summary["centre_pnl"] == 8
    assert summary["by_period"]["A"]["median_pnl"] == 1
    assert summary["by_period"]["B"]["passed"] == 3


@pytest.mark.parametrize("extra,match", [
    ({"with_holdout": ("C",)}, "tuning periods only"),
    ({"scenarios": {"x": {"trend.slow": 50}}}, "numeric cost"),
])
def test_neighbourhood_rejects_incomparable_scenarios(extra, match, loads, tmp_path, capsys):
    with pytest.raises(ValueError, match=match):
        _sweep(tmp_path, capsys, kind="neighbourhood", grid={"trend.fast": {"step": 1, "radius": 1}}, **extra)
    assert not loads


def test_neighbourhood_cannot_drop_invalid_point(tmp_path, capsys):
    with pytest.raises(ValueError, match="base point 1"):
        _sweep(tmp_path, capsys, kind="neighbourhood", grid={"trend.fast": {"step": 10, "radius": 1}})


def test_timing_agrees_with_run_and_never_loads_holdouts(loads, tmp_path, capsys):
    run = _run(CFG, tmp_path, capsys)
    loads.clear()
    rnd.main(["timing", "--config", str(tmp_path / "run.yaml")])
    out = _strict_json(capsys.readouterr().out)
    assert [p[0] for spec in loads for p in spec.periods] == list(out["periods"]) == ["A", "B"]
    for row in run["periods"][:2]:
        total = out["periods"][row["period"]]["windows"]["total"]
        assert total["strategy"]["net_pnl"] == pytest.approx(row["pnl_percent"] * 10)  # $1,000 balance
        # Without gates the strategy is its own signal at 1 oz.
        assert total["strategy"] == total["gated 1 oz"] == total["MA crossover"]

    def shifted(seed: str) -> dict:
        rnd.main(["timing", "--config", str(tmp_path / "run.yaml"), "--shifts", "50", "--seed", seed])
        return _strict_json(capsys.readouterr().out)

    study = shifted("1")
    assert study["periods"] == out["periods"] and "shifts" not in out  # the flags only add to the output
    assert study["shifts"] == shifted("1")["shifts"] != shifted("2")["shifts"]
    assert list(study["shifts"]["periods"]) == ["A", "B"]


def test_timing_compares_the_gates_with_the_crossover_at_1_oz_when_the_strategy_trades_2(tmp_path, capsys):
    path = tmp_path / "run.yaml"
    path.write_text(yaml.safe_dump({**CFG, "trend": {**CFG["trend"], "size": 2.0}}), encoding="utf-8")
    rnd.main(["timing", "--config", str(path), "--shifts", "20"])
    out = _strict_json(capsys.readouterr().out)
    for name, period in out["periods"].items():
        total = period["windows"]["total"]
        assert total["gated 1 oz"]["avg_units"] > 0
        assert total["strategy"]["avg_units"] == pytest.approx(2 * total["gated 1 oz"]["avg_units"])
        # No gates here, so at equal size they add nothing.
        assert total["gated 1 oz"] == total["MA crossover"]
        increment = out["shifts"]["periods"][name]["global"]["total"]["gate increment"]
        assert increment["actual"] == pytest.approx(0, abs=1e-5)


def test_mirrored_timing_is_labelled_and_reflects_each_period_in_its_first_close(tmp_path, capsys):
    path = tmp_path / "run.yaml"
    path.write_text(yaml.safe_dump(CFG), encoding="utf-8")

    def timing(*flags: str) -> dict:
        rnd.main(["timing", "--config", str(path), *flags])
        return _strict_json(capsys.readouterr().out)

    plain, mirrored = timing(), timing("--mirror", "--shifts", "20")
    assert "mirror" not in plain["run"] and plain["run"]["data_sha256"] == mirrored["run"]["data_sha256"]
    for name, start in (("A", dt.date(2024, 1, 1)), ("B", dt.date(2024, 2, 1))):
        prices = _prices(start, 2000.0)
        p0, last = prices.iloc[0], prices.iloc[-1]
        assert mirrored["run"]["mirror"][name] == {"time": prices.index[0].isoformat(), "close": p0}
        gold = {key: out["periods"][name]["windows"]["total"]["strategy"]["price_change"] for key, out in
                (("plain", plain), ("mirrored", mirrored))}
        assert gold == pytest.approx({"plain": last - p0, "mirrored": p0**2 / last - p0})
    assert list(mirrored["shifts"]["periods"]) == ["A", "B"]


def test_samples_follow_the_seed() -> None:
    grid = {"a": list(range(10)), "b": list(range(10))}
    one = sweep.sample_combos(grid, 5, seed=1)
    assert one == sweep.sample_combos(grid, 5, seed=1)
    assert one != sweep.sample_combos(grid, 5, seed=2)
    assert len(set(one)) == 5 and set(one) <= set(product(grid["a"], grid["b"]))
    small = {"a": [1, 2], "b": ["x", "y"]}
    assert sorted(sweep.sample_combos(small, 99, seed=0)) == sorted(product([1, 2], ["x", "y"]))  # fewer: all


def test_samples_ignore_the_order_of_the_grid_keys() -> None:
    grid = {"b": ["x", "y", "z"], "a": [1, 2, 3, 4, 5]}
    sample = sweep.sample_combos(grid, 6, seed=3)
    assert sample == sweep.sample_combos(dict(sorted(grid.items())), 6, seed=3)
    assert all(isinstance(a, int) and isinstance(b, str) for a, b in sample)  # in sorted key order: a, b


def test_a_sample_replays_from_its_json_output(tmp_path: Path, capsys) -> None:
    # The grid is written slow-before-fast; the JSON output lists it sorted. Same seed, same candidates.
    grid = {"trend.slow": [30, 40, 50, 60], "trend.fast": [4, 6, 8]}
    one = _sweep(tmp_path, capsys, grid=grid, kind="sample", n_candidates=5, seed=7, top_k=5)
    assert one["seed"] == 7 and one["candidates"] == 5
    assert list(one["grid"]) == ["trend.fast", "trend.slow"]
    replay = _sweep(
        tmp_path, capsys, grid=one["grid"], kind=one["sweep_kind"], n_candidates=one["candidates"],
        seed=one["seed"], top_k=5,
    )
    assert replay["topk"] == one["topk"]


@pytest.mark.parametrize("spec,match", [
    ({"seeds": 3}, "Unknown sweep keys"),
    ({"mode": "yeary"}, "mode"),
    ({"dd_cap_percent": float("nan")}, "positive number"),
    ({"grid": {"periods.score_exclude": [["B", "C"]]}}, "same scored periods"),
    ({"grid": {"periods.three_block.p2.end": ["2024-02-20"]}}, "same scored periods"),
])
def test_invalid_sweeps_fail_before_loading_prices(spec, match, loads, tmp_path, capsys):
    with pytest.raises(ValueError, match=match):
        _sweep(tmp_path, capsys, **{"grid": {"trend.slow": [30]}, **spec})
    assert not loads


def test_output_is_strict_json_with_run_details(tmp_path: Path, capsys) -> None:
    out = _run(CFG, tmp_path, capsys)
    assert out["periods"][-1]["period"] == "TOTAL" and out["periods"][-1]["sharpe_ci_lo"] is None  # was NaN

    run = out["run"]
    assert set(run) == {"commit", "dirty", "config_sha256", "data_sha256", "data_end", "calendar_rates_sha256"}
    assert run["commit"] is None or len(run["commit"]) == 7
    assert run["data_end"] == _prices(dt.date(2024, 2, 1), 2000.0).index[-1].isoformat()  # last bar of B
    assert _run(CFG, tmp_path, capsys)["run"] == run  # same code, config and data: same details

    slower = copy.deepcopy(CFG)
    slower["trend"]["slow"] = 40
    changed = _run(slower, tmp_path, capsys)["run"]
    assert changed["config_sha256"] != run["config_sha256"] and changed["data_sha256"] == run["data_sha256"]

    warm = copy.deepcopy(CFG)
    warm["periods"]["warmup_days"] = 5
    assert _run(warm, tmp_path, capsys)["run"]["data_sha256"] != run["data_sha256"]

    sweep = _sweep(tmp_path, capsys, grid={"trend.slow": [30, 40]})
    assert sweep["run"]["config_sha256"] == run["config_sha256"]  # the base config
    assert sweep["run"]["data_sha256"] == run["data_sha256"]


def test_run_details_follow_the_calendar_and_the_rates(tmp_path: Path, capsys, monkeypatch) -> None:
    calendar, rates = tmp_path / "events.csv", tmp_path / "fed_funds.csv"
    monkeypatch.setattr(rnd, "EVENT_CALENDAR", calendar)
    monkeypatch.setattr(rnd, "FED_FUNDS", rates)

    def details(event_time: str = "14:00", rate: str = "5.33", later: str = "") -> dict:
        calendar.write_text(f"date,time_et,event,scheduled,note\n2024-01-31,{event_time},FOMC,yes,\n", encoding="utf-8")
        rates.write_text(f"observation_date,DFF\n2024-01-31,{rate}\n{later}", encoding="utf-8")
        return _run(CFG, tmp_path, capsys)["run"]

    base = details()
    changed = {k for other in (details(event_time="10:00"), details(rate="5.50")) for k in base if other[k] != base[k]}
    assert changed == {"calendar_rates_sha256"}
    assert details(later="2026-01-02,3.64\n") == base  # rows after the last bar can't change the run
