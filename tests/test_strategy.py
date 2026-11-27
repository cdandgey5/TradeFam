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
    # previous day: flat session between 100 and 101, so PDL = 100
    prev = bars("2026-01-05", "09:30", [[100.5, 101, 100, 100.5]] * 78)
    return strategy.prepare(pd.concat([
        prev, bars("2026-01-06", "08:00", today_pre), bars("2026-01-06", "09:30", today_rth)]))


DAY = pd.Timestamp("2026-01-06").date()
PRE = [[99.5, 99.6, 99.0, 99.4]] * 6          # PML = 99.0 (first made at 08:00), highs stay under PDL


def test_retest_then_pml_break_hits_target():
    rth = [[99.4, 99.7, 99.3, 99.6],           # no touch
           [99.6, 100.05, 99.5, 99.55],        # retests PDL
           [99.5, 99.6, 98.7, 98.8],           # closes below PML -> entry signal
           [98.8, 98.9, 95.0, 95.2]] + [[95.2, 95.3, 95.0, 95.1]] * 5
    df = build(PRE, rth)
    sigs = strategy.find_signals(df, DAY, "X")
    assert len(sigs) == 1
    s = sigs[0]
    assert s.kind == "retest" and s.retest_time == "09:35" and s.time.strftime("%H:%M") == "09:40"
    assert abs(s.stop - (100.05 + 0.25 * s.atr)) < 1e-9    # swing high + 0.25 ATR
    trade = strategy.simulate(df, s)
    assert trade["reason"] == "target" and trade["R"] > 1.9


def test_premarket_retest_counts():
    pre = [[99.5, 99.6, 99.0, 99.4], [99.4, 99.95, 99.3, 99.5]] + [[99.5, 99.6, 99.2, 99.4]] * 4
    rth = [[99.4, 99.5, 98.7, 98.8]] + [[98.8, 98.9, 98.6, 98.7]] * 5
    sigs = strategy.find_signals(build(pre, rth), DAY, "X")
    assert sigs[0].kind == "retest" and sigs[0].retest_time == "08:05"


def test_break_without_retest_is_reference_only():
    rth = [[99.4, 99.5, 99.1, 99.2],
           [99.2, 99.3, 98.7, 98.8],           # closes below PML, PDL never retested
           [98.8, 100.5, 98.7, 100.4]] + [[100.4, 100.5, 100.3, 100.4]] * 5
    df = build(PRE, rth)
    sigs = strategy.find_signals(df, DAY, "X")
    assert [s.kind for s in sigs] == ["no_retest"]
    assert strategy.simulate(df, sigs[0])["reason"] == "stop"


def test_retest_after_the_break_does_not_count():
    rth = [[99.4, 99.5, 98.7, 98.8],           # breaks PML first
           [98.8, 100.1, 98.7, 99.5]] + [[99.5, 99.6, 98.5, 98.6]] * 5
    assert [s.kind for s in strategy.find_signals(build(PRE, rth), DAY, "X")] == ["no_retest"]


def test_no_setup_when_open_above_pdl():
    rth = [[100.2, 100.4, 99.9, 99.95]] + [[99.9, 100.0, 98.0, 98.1]] * 5
    assert strategy.find_signals(build(PRE, rth), DAY, "X") == []


def test_no_setup_when_premarket_holds_pdl():
    pre = [[100.5, 100.6, 100.2, 100.4]] * 6
    rth = [[99.8, 100.0, 99.0, 99.1]] * 6
    assert strategy.find_signals(build(pre, rth), DAY, "X") == []
