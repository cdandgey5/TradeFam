"""The rule itself. Used by both the backtest and the live scanner.

PDL = previous day's regular-session low.
PML = today's pre-market low.
Setup is valid when PML < PDL and the 9:30 open is below PDL.
Entry: the first regular-session candle that closes below PML.
  kind "retest":    after the pre-market low was made, price came back up to PDL
                    before breaking PML. This is the rule the scanner alerts on.
  kind "no_retest": PML broke with no PDL retest first. Backtest reference only.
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
    kind: str            # "retest" or "no_retest"
    time: pd.Timestamp   # start of the signal candle
    price: float         # close of the signal candle
    stop: float
    target: float        # based on signal close; backtest recomputes from real fill
    pdl: float
    pml: float
    atr: float
    retest_time: str = ""   # HH:MM of the first candle that retested PDL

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
    """At most one signal per day: the first close below PML. df must be prepare()d."""
    lv = levels(df, day)
    if lv is None:
        return []
    pdl, pml = lv["pdl"], lv["pml"]
    if not (pml < pdl and lv["open"] < pdl):
        return []

    today = df[df["date"] == day]
    rth = today[today["rth"]]
    pml_time = today.loc[today["pre"], "Low"].idxmin()
    # candles after the pre-market low (pre-market or regular) that reached PDL
    after = today[(today.index > pml_time) & (today["pre"] | today["rth"])]
    touches = after.index[after["High"] >= pdl * (1 - cfg.TOUCH_TOLERANCE_PCT / 100)]

    for i, (ts, bar) in enumerate(rth.iterrows()):
        if ts.time() >= WINDOW_END:
            break
        atr, close = bar["atr"], bar["Close"]
        if close >= pml:
            continue
        if pd.isna(atr) or atr <= 0:
            break
        prior = touches[touches < ts]
        lo = max(0, i - cfg.SWING_LOOKBACK_BARS + 1)
        stop = max(rth["High"].iloc[lo:i + 1].max() + cfg.STOP_BUFFER_ATR * atr,
                   close + cfg.MIN_RISK_ATR * atr)
        return [Signal(ticker, "retest" if len(prior) else "no_retest", ts, float(close),
                       float(stop), float(close - cfg.TARGET_R * (stop - close)), pdl, pml,
                       float(atr), prior[0].strftime("%H:%M") if len(prior) else "")]
    return []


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
            "reason": reason, "retest_time": sig.retest_time, "pdl": round(sig.pdl, 2), "pml": round(sig.pml, 2),
            "R": round((entry - exit_price - cost) / risk, 2)}
