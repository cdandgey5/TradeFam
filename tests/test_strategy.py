"""Checks the rule on hand-built candles. Run: python -m pytest"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tradefam import strategy  # noqa: E402

NY = "America/New_York"


def bars(day, start, rows):
    idx = pd.date_range(f"{day} {start}", periods=len(rows), freq="5min", tz=NY)
    return pd.DataFrame(rows, index=idx, columns=["Open", "High", "Low", "Close"]).assign(Volume=1)


def build(today_pre, today_rth):
    # previous day: flat session between 100 and 101, so PDL = 100, ATR = 1
    prev = bars("2026-01-05", "09:30", [[100.5, 101, 100, 100.5]] * 78)
    return strategy.prepare(pd.concat([
        prev, bars("2026-01-06", "08:00", today_pre), bars("2026-01-06", "09:30", today_rth)]))


DAY = pd.Timestamp("2026-01-06").date()
PRE = [[99.5, 99.6, 99.0, 99.4]] * 6          # PML = 99.0, below PDL 100


def test_entry_a_retest_rejection():
    rth = [[99.4, 99.7, 99.3, 99.6],           # no touch
           [99.6, 100.05, 99.5, 99.55],        # touches PDL, closes red below it -> A
           [99.5, 99.6, 97.0, 97.2]] + [[97.2, 97.3, 97.0, 97.1]] * 5
    df = build(PRE, rth)
    sigs = strategy.find_signals(df, DAY, "X")
    a = [s for s in sigs if s.kind == "A"]
    assert len(a) == 1 and a[0].time.strftime("%H:%M") == "09:35"
    assert abs(a[0].stop - (100.05 + 0.25 * a[0].atr)) < 1e-9   # candle high + 0.25 ATR
    trade = strategy.simulate(df, a[0])
    assert trade["reason"] == "target" and trade["R"] > 1.9


def test_entry_b_breakdown_and_stop():
    rth = [[99.4, 99.5, 99.1, 99.2],
           [99.2, 99.3, 98.7, 98.8],           # closes below PML 99.0 -> B
           [98.8, 100.5, 98.7, 100.4]] + [[100.4, 100.5, 100.3, 100.4]] * 5
    df = build(PRE, rth)
    sigs = strategy.find_signals(df, DAY, "X")
    assert [s.kind for s in sigs] == ["B"]
    assert strategy.simulate(df, sigs[0])["reason"] == "stop"


def test_no_setup_when_open_above_pdl():
    rth = [[100.2, 100.4, 99.9, 99.95]] + [[99.9, 100.0, 98.0, 98.1]] * 5
    assert strategy.find_signals(build(PRE, rth), DAY, "X") == []


def test_no_setup_when_premarket_holds_pdl():
    pre = [[100.5, 100.6, 100.2, 100.4]] * 6
    rth = [[99.8, 100.0, 99.0, 99.1]] * 6
    assert strategy.find_signals(build(pre, rth), DAY, "X") == []
