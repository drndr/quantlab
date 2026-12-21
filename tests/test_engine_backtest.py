import warnings
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from quantlab.engine import backtest
from quantlab.engine.backtest import backtest_positions_account_margin
from quantlab.engine.metrics import exposure_from_position
from quantlab.engine.trades import build_trade_ledger


@pytest.mark.parametrize("leverage", [20.0, None])
def test_backtest_numba_matches_python(monkeypatch, leverage):
    numba = pytest.importorskip("numba")
    if numba.config.DISABLE_JIT:
        pytest.skip("Numba JIT is disabled")

    compiled = backtest._bt_loop_numba
    dispatch = Mock(wraps=compiled)
    monkeypatch.setattr(backtest, "_bt_loop_numba", dispatch)

    # deterministic input
    rng = np.random.default_rng(0)
    idx = pd.date_range("2026-01-01", periods=2000, freq="5min")
    prices = pd.Series(100.0 + np.cumsum(rng.normal(0, 0.05, size=len(idx))), index=idx)
    pos = pd.Series(rng.choice([0.0, 1.0, 2.0], size=len(idx)), index=idx)
    swap = pd.Series(np.where(np.arange(len(idx)) % 288 == 0, 0.3, 0.0), index=idx)

    inputs = dict(
        prices=prices,
        positions_size=pos,
        leverage=leverage,
        fee_per_lot=3.5,
        spread_per_lot=7.0,
        swap_per_unit=swap,
    )
    expected = backtest_positions_account_margin(**inputs, use_numba=False)
    dispatch.assert_not_called()
    for mode in (True, None):
        actual = backtest_positions_account_margin(**inputs, use_numba=mode)
        dispatch.assert_called_once()
        dispatch.reset_mock()
        assert compiled.nopython_signatures
        pd.testing.assert_frame_equal(actual, expected, check_exact=True)


def test_backtest_falls_back_to_python_without_numba(monkeypatch):
    monkeypatch.setattr(backtest, "_bt_loop_numba", None)
    prices = pd.Series([100.0, 101.0, 103.0], index=pd.date_range("2024-01-02", periods=3, freq="5min"))
    pos = pd.Series(1.0, index=prices.index)
    for mode in (True, None):
        bt = backtest_positions_account_margin(prices=prices, positions_size=pos, use_numba=mode)
        assert bt["equity"].tolist() == [1000.0, 1000.0, 1002.0]


def test_backtest_lag_shifts_position_one_bar() -> None:
    idx = pd.date_range("2026-01-01", periods=6, freq="5min")
    prices = pd.Series([100, 101, 102, 103, 104, 105], index=idx, dtype=float)

    # Signal says: enter from t1 onward.
    pos = pd.Series([0, 1, 1, 1, 1, 1], index=idx, dtype=float)

    bt_lag0 = backtest_positions_account_margin(
        prices=prices,
        positions_size=pos,
        lag=0,
        fee_per_lot=0.0,
        spread_per_lot=0.0,
        use_numba=False,
    )
    bt_lag1 = backtest_positions_account_margin(
        prices=prices,
        positions_size=pos,
        lag=1,
        fee_per_lot=0.0,
        spread_per_lot=0.0,
        use_numba=False,
    )

    # With lag=1, the position series is shifted forward by one bar.
    assert bt_lag1["position"].tolist() == [0.0, 0.0, 1.0, 1.0, 1.0, 1.0]
    assert bt_lag0["position"].tolist() == [0.0, 1.0, 1.0, 1.0, 1.0, 1.0]

    # And pnl starts accruing one bar later (when position becomes active).
    assert bt_lag0["pnl"].iloc[2] > 0.0  # units held over price change 101->102
    assert bt_lag1["pnl"].iloc[2] == 0.0
    assert bt_lag1["pnl"].iloc[3] > 0.0


def test_a_blocked_entry_is_not_a_position() -> None:
    # 1 oz at $100 with 1x leverage needs $100 of margin; the account has $50.
    idx = pd.date_range("2026-01-01", periods=6, freq="5min", tz="UTC")
    prices = pd.Series([100, 101, 102, 103, 104, 105], index=idx, dtype=float)
    pos = pd.Series([0, 1, 1, 1, 0, 0], index=idx, dtype=float)
    inputs = dict(prices=prices, positions_size=pos, lag=0, initial_capital=50.0, leverage=1.0)
    bt = backtest_positions_account_margin(**inputs)
    assert (bt[["position", "lots", "contract_units"]] == 0.0).all().all()
    assert (bt["equity"] == 50.0).all()
    assert exposure_from_position(bt) == 0.0 and build_trade_ledger(bt).empty

    # Allowing the entry still leaves the margin warning enabled.
    with pytest.warns(UserWarning, match="Margin level"):
        allowed = backtest_positions_account_margin(**inputs, margin_policy="allow_negative")
    assert allowed["position"].tolist() == pos.tolist()

    # With the margin available, the same signal is held and reported.
    bt = backtest_positions_account_margin(prices=prices, positions_size=pos, lag=0, initial_capital=1000.0)
    assert bt["position"].tolist() == pos.tolist() and len(build_trade_ledger(bt)) == 1


# 2 oz long from $2,000 to $1,550 on a $1,000 account at 1:20: equity $100 against $155 of margin.
SLIDE_IDX = pd.date_range("2026-01-01", periods=6, freq="5min", tz="UTC")
SLIDE = pd.Series([2000, 2000, 1900, 1700, 1550, 1550], index=SLIDE_IDX, dtype=float)
SLIDE_POS = pd.Series([0, 2, 2, 2, 2, 0], index=SLIDE_IDX, dtype=float)


def test_a_margin_level_below_100_percent_warns_and_changes_nothing() -> None:
    with pytest.warns(UserWarning, match=r"below 100% at 2026-01-01 00:20\+00:00, lowest 65% .*"
                      r"equity \$100\.00, margin \$155\.00"):
        bt = backtest_positions_account_margin(prices=SLIDE, positions_size=SLIDE_POS, lag=0, initial_capital=1000.0)
    # No stop-out: the position is held to the signal's exit, as without the warning.
    assert bt["contract_units"].tolist() == [0.0, 2.0, 2.0, 2.0, 2.0, 0.0]
    assert bt["equity"].iloc[-1] == 100.0


def test_no_margin_warning_with_enough_equity_or_without_leverage() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        # Same slide on $10,000: the lowest level is 5,871%.
        backtest_positions_account_margin(prices=SLIDE, positions_size=SLIDE_POS, lag=0, initial_capital=10_000.0)
        # No margin model at all: nothing to warn about, whatever the equity.
        backtest_positions_account_margin(
            prices=SLIDE, positions_size=SLIDE_POS, lag=0, initial_capital=1000.0, leverage=None
        )


def test_intrabar_low_wick_warns_even_when_close_recovers() -> None:
    # 2 oz long from $2,000 on $1,000 at 1:20 (margin $200): bar 2 wicks down to $1,550
    # (intrabar equity $100 -> 50% margin level) before recovering to close at $1,980 ($960 equity).
    idx = pd.date_range("2026-01-01", periods=5, freq="5min", tz="UTC")
    close = pd.Series([2000.0, 2000.0, 1980.0, 1990.0, 2000.0], index=idx)
    low = pd.Series([1500.0, 2000.0, 1550.0, 1980.0, 1990.0], index=idx)  # bar 0 is flat -> must NOT warn
    pos = pd.Series([0.0, 2.0, 2.0, 2.0, 0.0], index=idx)

    # Without low: close-only check sees 485% margin -> no warning.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        bt_close = backtest_positions_account_margin(prices=close, positions_size=pos, lag=0, initial_capital=1000.0)

    # With low: bar 2 wick breaches 100% (50% intrabar) and warns without altering equity or positions.
    with pytest.warns(UserWarning, match=r"below 100% at 2026-01-01 00:10\+00:00, lowest 50% .* \(intrabar\) "
                      r"\(equity \$100\.00, margin \$200\.00\)"):
        bt_intra = backtest_positions_account_margin(
            prices=close, positions_size=pos, lag=0, initial_capital=1000.0, low=low, high=close
        )
    pd.testing.assert_frame_equal(bt_intra, bt_close)
