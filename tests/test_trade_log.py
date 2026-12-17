import numpy as np
import pandas as pd

from quantlab.engine.backtest import backtest_positions_account_margin
from quantlab.engine.trades import extract_trade_log


def test_extract_trade_log_numbers_segments_and_marks_the_last_open_trade():
    idx = pd.date_range("2026-01-01", periods=12, freq="5min")
    prices = pd.Series(np.linspace(100, 101, len(idx)), index=idx)

    pos = pd.Series([0, 1, 1, 0, 0, 2, 2, 2, 0, 0, 1, 1], index=idx, dtype=float)

    bt = backtest_positions_account_margin(prices=prices, positions_size=pos, lag=0, use_numba=False)
    log = extract_trade_log(bt)

    assert log["trade_id"].tolist() == [1, 2, 3]
    assert log["open"].tolist() == [False, False, True]
