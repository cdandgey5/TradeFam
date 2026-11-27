"""Build reports/report.html from the last backtest.   Run:  python report.py

The page is one self-contained file: open it in any browser, no internet needed.
backtest.py calls this automatically after every run.
"""
import json
from pathlib import Path

import pandas as pd

import config as cfg
from tradefam import data

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
BUCKETS = [("9:30 candle", "09:30", "09:30"), ("9:35 candle", "09:35", "09:35"),
           ("9:40 to 9:55", "09:40", "09:55"), ("10:00 to 10:55", "10:00", "10:55")]


def _stats(tr):
    from backtest import stats
    s = stats(tr)
    s["profit factor"] = None if s["profit factor"] == float("inf") else s["profit factor"]
    return s


def build():
    tr = pd.read_csv(REPORTS / "trades.csv", dtype={"signal_time": str, "exit_time": str, "retest_time": str})
    tr = tr.sort_values(["date", "signal_time", "ticker"]).reset_index(drop=True)

    bars = {}
    for tk, grp in tr.groupby("ticker"):
        df = data.load_cache(tk)
        mins = df.index.hour * 60 + df.index.minute
        df = df[(mins >= 240) & (mins < 960)]
        by_day = dict(tuple(df.groupby(df.index.strftime("%Y-%m-%d"))))
        for day in grp["date"].unique():
            d = by_day.get(day)
            if d is not None:
                bars[f"{tk}|{day}"] = [
                    [int(ts.hour * 60 + ts.minute), round(o, 2), round(h, 2), round(l, 2), round(c, 2)]
                    for ts, o, h, l, c in zip(d.index, d["Open"], d["High"], d["Low"], d["Close"])]

    dates = sorted(tr["date"].unique())
    equity = {"dates": dates}
    for k in ("retest", "no_retest"):
        daily = tr[tr["kind"] == k].groupby("date")["R"].sum()
        equity[k] = [round(float(v), 2) for v in daily.reindex(dates, fill_value=0).cumsum()]

    buckets = []
    for label, lo, hi in BUCKETS:
        row = {"label": label}
        for k in ("retest", "no_retest"):
            g = tr[(tr["kind"] == k) & (tr["signal_time"] >= lo) & (tr["signal_time"] <= hi)]["R"]
            row[k] = {"n": int(len(g)), "avg": round(float(g.mean()), 2) if len(g) else None,
                      "total": round(float(g.sum()), 1)}
        buckets.append(row)

    payload = {
        "tickers": sorted(tr["ticker"].unique()),
        "period": [dates[0], dates[-1]],
        "settings": {"touch": cfg.TOUCH_TOLERANCE_PCT, "buffer": cfg.STOP_BUFFER_ATR,
                     "target": cfg.TARGET_R, "slip": cfg.SLIPPAGE_PCT,
                     "window": f"{cfg.RTH_OPEN} to {cfg.ENTRY_WINDOW_END}"},
        "stats": {"retest": _stats(tr[tr["kind"] == "retest"]),
                  "no_retest": _stats(tr[tr["kind"] == "no_retest"]),
                  "All": _stats(tr)},
        "equity": equity, "buckets": buckets,
        "trades": json.loads(tr.to_json(orient="records")), "bars": bars,
    }
    html = (ROOT / "tradefam" / "report_template.html").read_text(encoding="utf-8")
    out = REPORTS / "report.html"
    out.write_text(html.replace("__DATA__", json.dumps(payload, separators=(",", ":"))),
                   encoding="utf-8")
    return out


if __name__ == "__main__":
    print(f"Saved: {build()}")
