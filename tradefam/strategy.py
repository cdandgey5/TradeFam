"""The rule itself. Used by both the backtest and the live scanner.

PDL = previous day's regular-session low.
PML = today's pre-market low.
Setup is valid when PML < PDL and the 9:30 open is below PDL.
  Entry A (retest rejection): red candle whose high reaches PDL and closes below it.
  Entry B (breakdown):        first candle that closes below PML.
"""
from dataclasses import dataclass, asdict
from datetime import time

import pandas as pd

import config as cfg


def _t(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


PRE_START, OPEN, CLOSE = _t(cfg.PREMARKET_START), _t(cfg.RTH_OPEN), _t(cfg.RTH_CLOSE)
WINDOW_END, FLAT = _t(cfg.ENTRY_WINDOW_END), _t(cfg.FLAT_TIME)


@dataclass
class Signal:
    ticker: str
    kind: str            # "A" or "B"
    time: pd.Timestamp   # start of the signal candle
    price: float         # close of the signal candle
    stop: float
    target: float        # based on signal close; backtest recomputes from real fill
    pdl: float
    pml: float
    atr: float

    def as_dict(self):
        return asdict(self)


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Add session flags and a 5-min ATR built from regular-session bars only."""
    df = df.copy()
    t = df.index.time
    df["date"] = df.index.date
    df["rth"] = (t >= OPEN) & (t < CLOSE)
    df["pre"] = (t >= PRE_START) & (t < OPEN)
    rth = df[df["rth"]]
    prev_close = rth["Close"].shift(1)
    tr = pd.concat([rth["High"] - rth["Low"],
                    (rth["High"] - prev_close).abs(),
                    (rth["Low"] - prev_close).abs()], axis=1).max(axis=1)
    # shift(1): a bar only knows the ATR of bars that finished before it
    df["atr"] = tr.rolling(cfg.ATR_PERIOD).mean().shift(1).reindex(df.index).ffill()
    return df


def levels(df: pd.DataFrame, day) -> dict | None:
    """PDL, PML and the 9:30 open for one day. None if data is missing."""
    dates = sorted(d for d in df.loc[df["rth"], "date"].unique() if d < day)
    if not dates:
        return None
    prev = df[(df["date"] == dates[-1]) & df["rth"]]
    today = df[df["date"] == day]
    pre, rth = today[today["pre"]], today[today["rth"]]
    if pre.empty or rth.empty or prev.empty:
        return None
    return {"pdl": float(prev["Low"].min()), "pml": float(pre["Low"].min()),
            "open": float(rth["Open"].iloc[0])}


def find_signals(df: pd.DataFrame, day, ticker: str) -> list[Signal]:
    """At most one A and one B signal for the given day. df must be prepare()d."""
    lv = levels(df, day)
    if lv is None:
        return []
    pdl, pml = lv["pdl"], lv["pml"]
    if not (pml < pdl and lv["open"] < pdl):
        return []

    rth = df[(df["date"] == day) & df["rth"]]
    out, found = [], set()
    for i, (ts, bar) in enumerate(rth.iterrows()):
        if ts.time() >= WINDOW_END or len(found) == 2:
            break
        atr = bar["atr"]
        if pd.isna(atr) or atr <= 0:
            continue
        close, kind, stop_base = bar["Close"], None, None

        touched = bar["High"] >= pdl * (1 - cfg.TOUCH_TOLERANCE_PCT / 100)
        if "A" not in found and touched and close < pdl and close < bar["Open"]:
            kind, stop_base = "A", bar["High"]
        elif "B" not in found and close < pml:
            lo = max(0, i - cfg.SWING_LOOKBACK_BARS + 1)
            kind, stop_base = "B", rth["High"].iloc[lo:i + 1].max()
        if kind is None:
            continue

        found.add(kind)
        stop = max(stop_base + cfg.STOP_BUFFER_ATR * atr, close + cfg.MIN_RISK_ATR * atr)
        out.append(Signal(ticker, kind, ts, float(close), float(stop),
                          float(close - cfg.TARGET_R * (stop - close)), pdl, pml, float(atr)))
    return out


def simulate(df: pd.DataFrame, sig: Signal) -> dict | None:
    """Short at the open of the candle after the signal. Returns the trade result in R."""
    day = sig.time.date()
    bars = df[(df["date"] == day) & df["rth"] & (df.index > sig.time)]
    if bars.empty:
        return None
    entry = float(bars["Open"].iloc[0])
    stop = max(sig.stop, entry + cfg.MIN_RISK_ATR * sig.atr)
    risk = stop - entry
    target = entry - cfg.TARGET_R * risk

    exit_price, reason, exit_time = None, None, None
    for ts, bar in bars.iterrows():
        if ts.time() >= FLAT:
            exit_price, reason, exit_time = float(bar["Open"]), "time", ts
            break
        # if stop and target are both inside one candle, assume the stop hit first
        if bar["High"] >= stop:
            exit_price, reason, exit_time = stop, "stop", ts
            break
        if bar["Low"] <= target:
            exit_price, reason, exit_time = target, "target", ts
            break
    if exit_price is None:
        exit_price, reason, exit_time = float(bars["Close"].iloc[-1]), "time", bars.index[-1]

    cost = 2 * cfg.SLIPPAGE_PCT / 100 * entry
    return {"ticker": sig.ticker, "kind": sig.kind, "date": day,
            "signal_time": sig.time.strftime("%H:%M"), "entry": round(entry, 2),
            "stop": round(stop, 2), "target": round(target, 2),
            "exit": round(exit_price, 2), "exit_time": exit_time.strftime("%H:%M"),
            "reason": reason, "pdl": round(sig.pdl, 2), "pml": round(sig.pml, 2),
            "R": round((entry - exit_price - cost) / risk, 2)}
