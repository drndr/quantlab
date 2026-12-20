"""Archive IC Markets quotes from the connected MetaTrader 5 terminal."""

from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import polars as pl

from .resampling import quote_ohlc

# IC Markets EU encodes server wall time in the tick epoch. Its midnight is
# 17:00 New York, including the weeks when US and European DST differ.
NY = ZoneInfo("America/New_York")
SHIFT = dt.timedelta(hours=7)


def _boundary(day: dt.date) -> dt.datetime:
    """UTC midnight expressed on the server clock, encoded as MT5 expects."""
    midnight = dt.datetime.combine(day, dt.time(), dt.UTC)
    return midnight.astimezone(NY).replace(tzinfo=dt.UTC) + SHIFT


def _server(mt) -> str:
    terminal, account = mt.terminal_info(), mt.account_info()
    if not terminal or not terminal.connected or not account or not account.server.startswith("ICMarketsEU-"):
        raise RuntimeError("connect MT5 to IC Markets EU before downloading")
    return account.server


def _quotes(mt, symbol: str, day: dt.date) -> pl.DataFrame:
    start, stop = _boundary(day), _boundary(day + dt.timedelta(days=1))
    ticks = mt.copy_ticks_range(symbol, start, stop, mt.COPY_TICKS_ALL)
    if ticks is None:
        raise OSError(f"MT5 tick request failed ({mt.last_error()[0]})")

    # MT5 includes the upper endpoint. Keep all ticks sharing a millisecond in feed order.
    fields = {k: ticks[k] for k in ticks.dtype.names if k != "time"}
    frame = pl.DataFrame(fields).filter(pl.col("time_msc") < int(stop.timestamp()) * 1000)
    wall = pl.from_epoch("time_msc", time_unit="ms") - SHIFT
    frame = frame.with_columns(ts=wall.dt.replace_time_zone(NY.key).dt.convert_time_zone("UTC"))
    ts = frame["ts"]
    if len(ts) and (not ts.is_sorted() or ts[0].date() != day or ts[-1].date() != day):
        raise ValueError("MT5 timestamps out of order or outside requested UTC day")
    bid, ask = pl.col("bid"), pl.col("ask")
    if not frame.select((bid.is_finite() & ask.is_finite() & (bid > 0) & (ask >= bid)).all()).item():
        raise ValueError("invalid bid/ask quotes")
    return frame


def _write(frame: pl.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".parquet.tmp")
    frame.write_parquet(tmp)
    tmp.replace(path)


def download(symbol: str, days: list[dt.date], args: argparse.Namespace) -> list[tuple[str, dt.date, str]]:
    try:
        import MetaTrader5 as mt
    except ImportError as e:
        raise RuntimeError('Install the Windows extra with pip install -e ".[mt5]"') from e

    if not mt.initialize():
        raise RuntimeError(f"cannot connect to MT5 ({mt.last_error()[0]})")
    errors = []
    try:
        server = _server(mt)
        if not mt.symbol_info(symbol):
            raise RuntimeError(f"{symbol} unavailable on {server}")
        if not args.quiet:
            print(f"{server}: archiving UTC quotes and midpoint bars", flush=True)
        total = 0
        for i, day in enumerate(days, 1):
            rel = Path(server) / symbol / str(day.year) / f"{day}.parquet"
            path = args.cache_dir / rel
            bars = {"5m": args.out_5m_ohlc / rel, "15m": args.out_15m_ohlc / rel}
            try:
                refresh = args.overwrite or not path.exists()
                if refresh:
                    quotes = _quotes(mt, symbol, day)
                    if _server(mt) != server:
                        raise RuntimeError("MT5 server changed during download")
                    # The terminal's history can roll forward past an archived day.
                    if path.exists() and len(quotes) < pl.scan_parquet(path).select(pl.len()).collect().item():
                        raise ValueError("fewer ticks than archived, keeping existing quotes")
                    if quotes.is_empty():
                        if not args.quiet and day.weekday() < 5:
                            print(f"{symbol} {day}: no ticks (closure or unavailable history)")
                        continue
                elif all(p.exists() for p in bars.values()):
                    continue
                else:
                    quotes = pl.read_parquet(path, columns=["ts", "bid", "ask"])
                mid = quotes.select("ts", ((pl.col("bid") + pl.col("ask")) / 2).alias("mid"))
                for rule, dest in bars.items():
                    if refresh or not dest.exists():
                        _write(quote_ohlc(mid, rule), dest)
                if refresh:
                    _write(quotes, path)
                    total += len(quotes)
            except RuntimeError as e:
                errors.append((symbol, day, str(e)))
                errors.extend((symbol, d, f"not attempted after error on {day}") for d in days[i:])
                break
            except (OSError, ValueError, pl.exceptions.PolarsError) as e:
                errors.append((symbol, day, str(e)))
            if not args.quiet and i % 10 == 0:
                print(f"{symbol}: {i}/{len(days)} days, {total:,} ticks, {len(errors)} errors", flush=True)
        if not args.quiet:
            print(f"{symbol}: archived {total:,} ticks")
    finally:
        mt.shutdown()
    return errors
