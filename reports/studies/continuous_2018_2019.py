"""Frozen 2018–19 account study. Run from the repo root only on an explicit holdout request."""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from quantlab.baselines import run_baseline
from quantlab.configs.schema import validate_config_file
from quantlab.engine.backtest import MARGIN_CALL_LEVEL, STOP_OUT_LEVEL, intrabar_equity_low, margin_levels
from quantlab.engine.metrics import drawdown_episodes, max_drawdown_percent, sharpe_bootstrap, start_metrics
from quantlab.pipeline import backtest_config, prepare_periods, run_config_periods

HERE = Path(__file__).parent
STAMPS = Path("src/quantlab/configs/research")
END = date(2019, 12, 31)
PERIODS = [("continuous", date(2018, 1, 1), END), ("restart", date(2019, 1, 1), END)]


def analyse(version, run, bars, cfg):
    f = run["continuous"]
    b = bars.loc[f.index]
    assert b.index.is_unique and b.index.is_monotonic_increasing and b.notna().all().all()
    capital = cfg.initial_capital
    eq = f.equity
    held = f.contract_units.shift(fill_value=0)
    assert held.isin([0, 2]).all()
    move = b.close.diff().fillna(0)
    gross = held * move
    volume = f.lots.diff().fillna(f.lots).abs()
    commission = volume * cfg.fee_per_lot
    spread = volume * cfg.spread_per_lot
    np.testing.assert_allclose(spread + commission, f.costs)
    np.testing.assert_allclose(capital + (gross - spread - commission - f.swap).cumsum(), eq, rtol=0, atol=1e-8)

    # Model swap at the start of the rollover bar, fees at the close. Long only.
    kw = dict(low=b.low.to_numpy(), high=b.high.to_numpy(), swap=f.swap.to_numpy())
    args = b.close.to_numpy(), eq.to_numpy(), f.contract_units.to_numpy()
    low = pd.Series(intrabar_equity_low(*args, **kw), index=f.index)
    level = pd.Series(margin_levels(*args, cfg.leverage, **kw), index=f.index)
    pre_fill = eq + f.costs
    high = pre_fill + held * (b.high - b.close)
    np.testing.assert_allclose(low, np.minimum(eq, pre_fill + held * (b.low - b.close)), atol=1e-8)
    # Completed highs precede this bar's low. This bar's high always precedes the closing fill.
    peak = high.cummax().clip(lower=capital)
    prior = peak.shift(fill_value=capital)
    known = np.minimum(low / prior, eq / peak) - 1
    adverse = low / peak - 1  # assume high before low within every bar
    close_dd = eq / eq.cummax() - 1
    entries = ((held == 0) & (f.contract_units > 0)).astype(int)
    out = pd.DataFrame(dict(entries=entries, gold_move=move, gross=gross, commission=commission, spread=spread,
                            swap=f.swap, net=f.pnl, equity=eq, close_dd_pct=100 * close_dd,
                            low_equity=low, adverse_dd_pct=100 * adverse, margin_pct=100 * level))
    out["margin_pct"] = out.margin_pct.replace(np.inf, np.nan)
    print(version, len(f), eq.index[0], eq.index[-1], "held %", (held > 0).mean() * 100)
    print("summary", start_metrics(f, b.close, capital, cfg.leverage, low=b.low, high=b.high))
    print("Sharpe", sharpe_bootstrap(eq), "largest close episode", drawdown_episodes(eq, 1))
    print("first 20% drawdown (close, high to low)", f.index[close_dd <= -.2].min(), f.index[adverse <= -.2].min())
    print("first confirmed 20% breach", f.index[known <= -.2].min())
    print("intrabar DD known/adverse %", known.min() * 100, adverse.min() * 100,
          "dollars", np.minimum(low - prior, eq - peak).min(), (low - peak).min())
    i = adverse.idxmin()
    print("high", high.loc[:i].idxmax(), peak[i], "low", i, low[i], "min equity", low.idxmin(), low.min())
    print("min margin", level.idxmin(), level.min() * 100, "warning bars", (level < MARGIN_CALL_LEVEL).sum(),
          "stop bars", (level <= STOP_OUT_LEVEL).sum(), "end DD", close_dd.iloc[-1] * 100)
    print("largest close dollar DD", (eq - eq.cummax()).min(), "end units", f.contract_units.iloc[-1])
    reset = run["restart"]
    carried = eq.loc[reset.index]
    np.testing.assert_array_equal(reset.contract_units, f.contract_units.loc[reset.index])
    np.testing.assert_allclose(reset.pnl, f.pnl.loc[reset.index], atol=1e-8)
    # Match the data loader's within-session gap definition.
    step = pd.Timedelta(minutes=5)
    local = (f.index - step).tz_convert("America/New_York").tz_localize(None)
    session = (local - pd.Timedelta(hours=18)).normalize()
    gaps = (f.index[1:] - f.index[:-1] > step) & (session[1:] == session[:-1])
    print("within-session gaps, held across", gaps.sum(), (held.iloc[1:].to_numpy()[gaps] != 0).sum())
    print("2019 fresh vs carry: end", reset.equity.iloc[-1], carried.iloc[-1],
          "local drawdown %", max_drawdown_percent(reset.equity), max_drawdown_percent(carried),
          "unit mismatches", (reset.contract_units != f.contract_units.loc[reset.index]).sum(),
          "max P&L difference", (reset.pnl - f.pnl.loc[reset.index]).abs().max())
    return out


def aggregate(frame, freq):
    times = frame.index.tz_convert(None)
    by = frame.groupby(times.to_period(freq))
    return by.agg(dict(entries="sum", gold_move="sum", gross="sum", commission="sum", spread="sum", swap="sum", net="sum",
                       equity="last", close_dd_pct="min", low_equity="min", adverse_dd_pct="min", margin_pct="min"))


def main():
    configs = {v: validate_config_file(STAMPS / f"trend_based_gates_{v}.yaml") for v in ("v6", "v4")}
    assert configs["v6"]["pipeline"][-1]["gate"] == "clock_block"
    assert configs["v4"] == dict(configs["v6"], pipeline=configs["v6"]["pipeline"][:-1])
    prepared = prepare_periods(configs["v6"], PERIODS)
    bars = prepared[0].context["bars_5m"]
    frames = {}
    for version, cfg in configs.items():
        run = run_config_periods(cfg, prepared=prepared)
        frame = analyse(version, run, bars, backtest_config(cfg))
        frames[version] = frame
        print(aggregate(frame, "Y").round(3).to_string())
        print(aggregate(frame, "Q").round(3).to_string())
    bh = run_baseline("buy_and_hold", configs["v6"], prepared=prepared[:1])["continuous"].equity
    print("Buy and hold end / close DD", bh.iloc[-1], max_drawdown_percent(bh))
    delta = frames["v6"] - frames["v4"]
    print("v6 minus v4", delta[["entries", "gross", "spread", "commission", "swap", "net"]].sum())
    for version, frame in frames.items():
        worst = frame.close_dd_pct.idxmin()
        top = frame.equity.loc[:worst].idxmax()
        loss = frame.loc[top:worst].iloc[1:]
        print(version, "peak to trough", loss[["gross", "commission", "spread", "swap", "net"]].sum().round(4).to_dict())
        print("recovery from trough", frame.equity.iloc[-1] - frame.equity[worst],
              "last close >= initial", frame.index[frame.equity >= 1000].max())
    monthly = pd.concat({v: aggregate(f, "M") for v, f in frames.items()}, names=["version", "month"])
    monthly.to_csv(HERE / "raw/continuous_2018_2019.csv", float_format="%.6f")
    print(monthly.loc["v6", ["gold_move", "net", "equity", "close_dd_pct", "low_equity"]].round(2).to_string())
    return frames, bh


def chart(daily):
    """Optional study figure. Requires matplotlib."""
    import matplotlib.dates as mdates
    from matplotlib.figure import Figure
    from matplotlib.ticker import StrMethodFormatter

    fig = Figure(figsize=(10.5, 6), dpi=144, facecolor="white")
    a, d = fig.subplots(2, 1, sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    fig.subplots_adjust(left=.085, right=.88, bottom=.10, top=.81, hspace=.22)
    ink, blue, amber, red = "#1c3147", "#0066a4", "#bc6906", "#b63c39"
    fig.text(.085, .927, "One $1,000 account through 2018 and 2019", fontsize=18, weight="bold", color=ink)
    fig.text(.085, .88, "Daily closing equity in USD   /   Fixed 2 oz for v6 and v4   /   No January reset",
             color="#495d70", fontsize=10)
    for ax in (a, d):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=7, colors="#465b6b", labelsize=9)
        ax.grid(axis="y", color="#e2e8ee", linewidth=.7)
        ax.axvline(pd.Timestamp("2019-01-01"), ls="--", color="#a6b0bd", lw=1)
    for key, label, c in [("gold", "Gold¹", amber), ("v4", "v4", "#768599"), ("v6", "v6", blue)]:
        a.plot(daily.index, daily[key], lw=1.5 if key == "v6" else 1.15, color=c, label=label)
        a.text(1.012, daily[key].iloc[-1] + {"v4": 9, "v6": -9, "gold": 0}[key], f"{label}  ${daily[key].iloc[-1]:,.0f}", transform=a.get_yaxis_transform(),
               color=c, va="center", weight="bold", fontsize=9)
    a.set(ylim=(710, 1230), yticks=range(800, 1201, 100))
    a.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    a.axhline(1000, lw=.9, color=ink, alpha=.5)
    d.set_title("v6  /  Deepest intrabar drawdown each day", loc="left", fontsize=10, color=ink, weight="bold")
    d.fill_between(daily.index, daily.dd, 0, color="#e1eff8")
    d.plot(daily.index, daily.dd, color=blue, lw=1.2)
    d.axhline(-20, color=red, ls="--", lw=1)
    d.text(1.012, -20, "20% limit", color=red, va="center", transform=d.get_yaxis_transform(), fontsize=9)
    d.fill_between(daily.index, daily.dd, -20, where=daily.dd < -20, color="#f0a29b", interpolate=True)
    d.set(ylim=(-32, 0), yticks=[0, -10, -20, -30], xlim=(pd.Timestamp("2018-01-01"), pd.Timestamp("2020-01-01")))
    d.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    d.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    d.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    fig.text(.085, .018, "¹ Unlevered buy and hold without costs. Drawdown assumes the high precedes the low within a five-minute bar.",
             fontsize=8.5, color="#495d70")
    fig.savefig(HERE / "continuous_2018_2019.png")


if __name__ == "__main__":
    import sys

    frames, bh = main()
    if "--plot" in sys.argv:
        daily = pd.DataFrame({"v6": frames["v6"].equity, "v4": frames["v4"].equity,
                              "gold": bh, "dd": frames["v6"].adverse_dd_pct})
        chart(daily.resample("D").agg(dict(v6="last", v4="last", gold="last", dd="min")).dropna())
