"""Download 5-minute candles (with pre-market) from Yahoo Finance and cache them.

Yahoo only serves the last ~60 days of 5-min data. Every download is merged
into data/<TICKER>_5m.csv, so history grows the longer you keep using the tool.
"""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
COLS = ["Open", "High", "Low", "Close", "Volume"]
NY = "America/New_York"


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df[COLS].dropna(subset=["Open", "High", "Low", "Close"])
    idx = pd.DatetimeIndex(df.index)
    idx = idx.tz_localize("UTC") if idx.tz is None else idx
    df.index = idx.tz_convert(NY)
    df.index.name = "Datetime"
    return df[~df.index.duplicated(keep="last")].sort_index()


def download(ticker: str, period: str = "59d") -> pd.DataFrame:
    import yfinance as yf

    raw = yf.download(ticker, period=period, interval="5m", prepost=True,
                      auto_adjust=False, progress=False, threads=False)
    if raw is None or raw.empty:
        return pd.DataFrame(columns=COLS)
    return _clean(raw)


def load_cache(ticker: str) -> pd.DataFrame:
    path = DATA_DIR / f"{ticker}_5m.csv"
    if not path.exists():
        return pd.DataFrame(columns=COLS)
    df = pd.read_csv(path, index_col=0)
    df.index = pd.to_datetime(df.index, utc=True)
    return _clean(df)


def update(ticker: str) -> pd.DataFrame:
    """Download fresh data, merge with the local cache, save, return everything."""
    old, new = load_cache(ticker), download(ticker)
    frames = [f for f in (old, new) if not f.empty]
    if not frames:
        return new
    df = pd.concat(frames)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(DATA_DIR / f"{ticker}_5m.csv")
    return df
