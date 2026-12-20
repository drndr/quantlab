"""Replay the frozen v4 gate study and its post-hoc checks. Run from the repo root."""
import hashlib
import json
import platform
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from quantlab.configs.schema import validate_config_file
from quantlab.engine.metrics import (
    _trading_day_closes, daily_returns_from_equity, max_drawdown_dollars,
    max_drawdown_percent, sharpe_from_returns,
)
from quantlab.engine.trades import build_trade_ledger, trade_summary, trade_windows
from quantlab.periods import tuning_periods
from quantlab.pipeline import backtest_config, decision_allow_mask, prepare_periods
from quantlab.rnd import _run_details, _strict
from quantlab.strategies import TrendStrategyWithGates
from quantlab.strategies.gates.filters import EMASeparationGate

STAMP = ROOT / "src/quantlab/configs/research/trend_based_gates_v4.yaml"
CLOCKS = {"NY": {"tz": "America/New_York", "rollover_hour": 17},
          "UTC": {"tz": "UTC", "rollover_hour": 0}}
SEED, TRIALS, BOOT, BLOCK = 42, 500, 5000, 20
MARGIN = -0.15


def daily_trend(pos, prices, context):
    # Preserve the original calendar-day signal under both scoring clocks.
    close = prices.resample("1D").last().dropna()
    ema = close.ewm(span=20, adjust=False, min_periods=20).mean()
    return pos.where((close > ema).shift().reindex(pos.index).ffill().fillna(False), 0.0)


def expansion(pos, prices, context):
    # Original left-labelled hourly buckets of 15m closes, available next hour.
    bars = context["bars_15m"].resample("1h").agg(
        {"high": "max", "low": "min", "close": "last"}).dropna()
    prev = bars.close.shift()
    tr = pd.concat([bars.high - bars.low, (bars.high - prev).abs(), (bars.low - prev).abs()], axis=1)
    atr = tr.max(axis=1).rolling(14).mean()
    rising = (atr > atr.shift(24)).shift()
    return pos.where(rising.reindex(pos.index).ffill().fillna(False), 0.0)


def overlap(pos, prices, context):
    active = pos > 0
    start = active & ~active.shift(fill_value=False)
    hour = pos.index.hour.to_series(index=pos.index).where(start).ffill()
    return pos.where(hour.between(13, 16), 0.0)


def variants(cfg):
    """Study gates stay local. All variants use the stamped sizing, calendar and costs."""
    runs = [TrendStrategyWithGates.from_config(cfg) for _ in range(7)]
    band = runs[0].gates[0]
    sign = EMASeparationGate(**{**cfg["pipeline"][0]["params"], "sep_k": 0.0})

    def entry_held(pos, prices, context):
        eligible = sign(pos, prices, context) > 0
        entered = band(pos, prices, context) > 0
        return pos.where(eligible & entered.groupby((~eligible).cumsum()).cummax(), 0.0)

    runs[1].gates[0] = sign
    assert cfg["pipeline"][-1]["gate"] == "shock_exit"
    runs[2].gates.pop()
    runs[3].gates.insert(0, daily_trend)
    runs[4].gates.append(expansion)
    runs[5].gates[0] = entry_held
    runs[6].gates.append(overlap)
    return runs


def row_sharpe(returns):
    """Vectorized equivalent of sharpe_from_returns, checked against it below."""
    return np.sqrt(252) * returns.mean(axis=1) / returns.std(axis=1, ddof=1)


def bootstrap(base, candidate, block=BLOCK, circular=False):
    """Use the same dates for both strategies, then subtract their Sharpes."""
    pd.testing.assert_index_equal(base.index, candidate.index)
    n = len(base)
    rng = np.random.default_rng(SEED)
    starts = rng.integers(n if circular else n - block + 1, size=(BOOT, (n + block - 1) // block))
    idx = (starts[:, :, None] + np.arange(block)).reshape(BOOT, -1)[:, :n] % n
    diff = row_sharpe(candidate.to_numpy()[idx]) - row_sharpe(base.to_numpy()[idx])
    np.testing.assert_allclose(diff[0], sharpe_from_returns(candidate.iloc[idx[0]])
                               - sharpe_from_returns(base.iloc[idx[0]]), atol=1e-12)
    lo, lower95, hi = np.percentile(diff, [2.5, 5, 97.5])
    return {"delta": sharpe_from_returns(candidate) - sharpe_from_returns(base),
            "ci95": [lo, hi], "one_sided_lower95": lower95}


def sensitivity(base, candidate):
    years = base.index.year
    result = {"moving": bootstrap(base, candidate), "circular": bootstrap(base, candidate, circular=True)}
    result["annual_delta"] = {
        str(y): sharpe_from_returns(candidate[years == y]) - sharpe_from_returns(base[years == y])
        for y in sorted(set(years))
    }
    for kind in ("moving", "circular"):
        result[kind]["other_blocks_lower_2.5pct"] = {
            k: bootstrap(base, candidate, k, kind == "circular")["ci95"][0] for k in (5, 10, 40, 60)
        }
    if 2025 in years:
        result["without_2025"] = bootstrap(base[years < 2025], candidate[years < 2025])
    return result


def control_masks(base, trades, prices, bt):
    """Select whole v4 trades. With fixed lots we can reuse net P&L if all entries fit."""
    ledger = trades[0]
    masks = {}
    for i in (3, 4):
        rng = np.random.default_rng(SEED)
        keep = np.ones((TRIALS, len(ledger)), dtype=bool)
        for row in keep:
            row[rng.choice(len(ledger), len(ledger) - len(trades[i]), replace=False)] = False
        masks[i] = keep

    # Window applies to the decision close, one bar before the executed entry.
    entry = base.index.get_indexer(ledger.index)
    assert (entry >= bt.lag).all()
    hours = base.index[entry - bt.lag].hour.to_numpy()
    masks[6] = np.array([(hours >= h) & (hours < h + 4) for h in range(21)])
    required = (prices.loc[ledger.index] * base.contract_units.loc[ledger.index]).to_numpy() / bt.leverage
    for keep in masks.values():
        pnl = keep * ledger.pnl_net.to_numpy()
        before = bt.initial_capital + pnl.cumsum(axis=1) - pnl
        if (keep & (before < required)).any():
            raise ValueError("A control would skip an entry for margin. Replay via the full engine.")
    return masks


def controls(frames, masks, returns, clock, capital):
    """Attribute net P&L including the exit bar to each trade and trading day."""
    base = frames[0]
    ends = _trading_day_closes(pd.Series(np.arange(len(base)), index=base.index), **clock).to_numpy(int)
    ids, _, window = trade_windows(base.position)
    daily = np.zeros((ids.max(), len(ends)))
    np.add.at(daily, (ids[window].to_numpy() - 1, ends.searchsorted(np.flatnonzero(window))),
              base.pnl[window].to_numpy())
    np.testing.assert_allclose(capital + daily.sum(axis=0).cumsum(), base.equity.iloc[ends])

    out = {}
    for i, keep in masks.items():
        equity = capital + (keep @ daily).cumsum(axis=1)
        scores = row_sharpe(np.diff(equity, axis=1) / equity[:, :-1])
        actual = sharpe_from_returns(returns[i])
        if i == 6:
            np.testing.assert_allclose(equity[13], frames[6].equity.iloc[ends])
            scores[13] = actual  # count the exact self-tie despite floating point summation order
            out[i] = {"p": np.mean(scores >= actual), "windows_ge": np.sum(scores >= actual)}
        else:
            ge = scores >= actual
            out[i] = {"p": (ge.sum() + 1) / (TRIALS + 1), "trials_ge": ge.sum(),
                      "first_200_ge": ge[:200].sum(), "removed": len(daily) - keep[0].sum()}
    return out


def stats(frame, trades, base, reference, capital):
    eq = frame.equity
    trough = (eq / eq.cummax()).idxmin()
    losses = trades.pnl_net < 0
    return {
        "return_pct": 100 * (eq.iloc[-1] / capital - 1), "min_equity": eq.min(),
        "dd_pct": max_drawdown_percent(eq), "dd_usd": max_drawdown_dollars(eq),
        "dd_dates": [eq.loc[:trough].idxmax().isoformat(), trough.isoformat()],
        "exposure_pct": 100 * frame.position.ne(0).mean(),
        "costs_usd": frame.costs.sum() + frame.swap.sum(),
        "worst_usd": trades.pnl_net.min(), "loss_streak": losses.groupby((~losses).cumsum()).sum().max(),
        "trades": len(trades), "win_rate": trades.win.mean(),
        "changed_bars": (base.position != frame.position).sum(),
        "new_entries": len(trades.index.difference(reference.index)),
        "missing_entries": len(reference.index.difference(trades.index)),
    }


def evaluate(cfg, period):
    bt = backtest_config(cfg)
    px = period.prices
    start = pd.Timestamp(period.start, tz="UTC")
    mask = decision_allow_mask(px.index, period.load_start, period.end, cfg=cfg, lag=bt.lag)
    ctx = {**period.context, "allow_mask": mask}
    runs = variants(cfg)

    def backtest(strategy, config=bt):
        return strategy.run_backtest(px, context=ctx, config=config, evaluate_from=start).df

    frames = [backtest(s) for s in runs]
    base = frames[0]
    for strategy, frame in zip(runs, frames):
        pd.testing.assert_index_equal(frame.index, px.loc[start:].index)
        signal = strategy.generate_positions(px, context=ctx).loc[start:]
        np.testing.assert_array_equal(frame.position, signal.shift(1, fill_value=0))
    trades = [build_trade_ledger(f).set_index("entry_time") for f in frames]
    assert all(t.index.is_unique and not t.empty for t in trades)
    metrics = {i: stats(f, trades[i], base, trades[0], bt.initial_capital) for i, f in enumerate(frames)}
    for i in (0, 5):
        summary = trade_summary(trades[i])
        metrics[i].update({k: summary[k] for k in ("avg_bars", "avg_win", "avg_loss")})

    # Count before downstream gates, trimming only after warming the indicators.
    raw = runs[0]._crossover(px)[1]
    normal, held = (runs[i].gates[0](raw, px, ctx) for i in (0, 5))
    metrics[5]["extra_signal_bars"] = (held > normal).loc[start:].sum()
    htf = ctx["bars_15m"].close
    a, b = (runs[i].gates[0](pd.Series(1., index=htf.index), htf, ctx) for i in (0, 1))
    metrics[1]["changed_15m_bars"] = (a != b).loc[start:].sum()

    # Removal leaves entry times unchanged. Match only trades whose exit actually moved.
    original, longer = trades[0], trades[2]
    pd.testing.assert_index_equal(original.index, longer.index)
    changed = longer.exit_time != original.exit_time
    paired = (longer.pnl_net - original.pnl_net)[changed]
    np.testing.assert_allclose(paired.sum(), frames[2].equity.iloc[-1] - base.equity.iloc[-1])
    metrics[2]["shock_delta_usd_by_entry"] = {date.isoformat(): v for date, v in paired.items()}
    metrics[2]["mean_shock_delta_usd"] = paired.mean()

    masks = control_masks(base, trades, px, bt)
    stress = replace(bt, fee_per_lot=2 * bt.fee_per_lot, spread_per_lot=2 * bt.spread_per_lot)
    doubled = [backtest(s, stress).equity for s in runs[:2]]
    result = {"metrics": metrics}
    for method, clock in CLOCKS.items():
        returns = [daily_returns_from_equity(f.equity, **clock) for f in frames]
        stressed = [sharpe_from_returns(daily_returns_from_equity(eq, **clock)) for eq in doubled]
        result[method] = {
            "sharpe": {i: sharpe_from_returns(r) for i, r in enumerate(returns)},
            "controls": controls(frames, masks, returns, clock, bt.initial_capital),
            "band": sensitivity(*returns[:2]),
            "band_double_fee_spread_delta": stressed[1] - stressed[0],
        }
    return result


def screen(periods, method):
    """Preregistered point-estimate rules. The paired bootstrap is a separate follow-up."""
    scores = [p[method]["sharpe"] for p in periods]
    metrics = [p["metrics"] for p in periods]
    passed = {
        1: all(s[1] - s[0] >= MARGIN for s in scores),
        2: all(m[2]["dd_pct"] >= m[0]["dd_pct"] - 5 and
               m[2]["worst_usd"] >= 2 * m[0]["worst_usd"] for m in metrics),
        5: all(s[5] > s[0] for s in scores) and all(m[5]["dd_pct"] >= m[0]["dd_pct"] - 3 for m in metrics),
    }
    # Both periods must pass. Apply Holm step-down to the three worst-period p-values.
    worst = {i: max(p[method]["controls"][i]["p"] for p in periods) for i in (3, 4, 6)}
    adjusted = {}
    running = 0.0
    for j, i in enumerate(sorted(worst, key=worst.get)):
        running = max(running, (len(worst) - j) * worst[i])
        adjusted[i] = min(1., running)
        passed[i] = adjusted[i] < 0.05 and all(s[i] > s[0] for s in scores)
    return {"passed": sorted(i for i in passed if passed[i]), "holm_p": adjusted}


def main():
    cfg = validate_config_file(STAMP)
    prepared = prepare_periods(cfg, tuning_periods(cfg))
    assert [p.name for p in prepared] == ["2020-2022", "2023-2025"]
    periods = {p.name: evaluate(cfg, p) for p in prepared}
    results = {
        "inputs": _run_details(cfg, [prepared]), "stamp": STAMP.name,
        "stamp_sha256": hashlib.sha256(STAMP.read_bytes()).hexdigest(),
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
        "seed": SEED, "trials": TRIALS, "bootstrap": BOOT, "block": BLOCK, "margin": MARGIN,
        "clocks": CLOCKS, "screen": {k: screen(periods.values(), k) for k in CLOCKS},
        "periods": periods,
    }
    output = Path(__file__).with_name("experiment_results.json")
    output.write_text(json.dumps(_strict(results), indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(output, results["screen"])


if __name__ == "__main__":
    main()
