"""Backtest the PDL / PML short setup.   Run:  python backtest.py

Outputs reports/trades.csv (every trade) and reports/summary.md (the stats).
"""
import sys
from pathlib import Path

import pandas as pd

import config as cfg
from tradefam import data, strategy

REPORTS = Path(__file__).resolve().parent / "reports"


def stats(tr: pd.DataFrame) -> dict:
    r = tr.sort_values(["date", "signal_time"])["R"]
    wins, losses = r[r > 0].sum(), -r[r < 0].sum()
    equity = r.cumsum()
    return {"trades": len(r), "win %": round(100 * (r > 0).mean(), 1),
            "avg R": round(r.mean(), 2), "total R": round(r.sum(), 1),
            "profit factor": round(wins / losses, 2) if losses else float("inf"),
            "max drawdown R": round((equity.cummax().clip(lower=0) - equity).max(), 1)}


def table(rows: dict) -> str:
    df = pd.DataFrame(rows).T
    head = "| " + " | ".join(["group"] + list(df.columns)) + " |"
    sep = "|" + "---|" * (len(df.columns) + 1)
    body = ["| " + " | ".join([str(k)] + [f"{v:g}" for v in row]) + " |"
            for k, row in zip(df.index, df.values)]
    return "\n".join([head, sep] + body)


def run(tickers, offline=False):
    trades, days, setups = [], 0, 0
    for tk in tickers:
        raw = data.load_cache(tk) if offline else data.update(tk)
        if raw.empty:
            print(f"{tk}: no data, skipped")
            continue
        df = strategy.prepare(raw)
        tk_days = sorted(df.loc[df["rth"], "date"].unique())
        days += len(tk_days)
        n = 0
        for day in tk_days:
            sigs = strategy.find_signals(df, day, tk)
            setups += bool(sigs)
            for s in sigs:
                t = strategy.simulate(df, s)
                if t:
                    trades.append(t)
                    n += 1
        print(f"{tk}: {len(tk_days)} days ({tk_days[0]} to {tk_days[-1]}), {n} trades")
    return pd.DataFrame(trades), days, setups


def main():
    offline = "--offline" in sys.argv
    tickers = [a.upper() for a in sys.argv[1:] if not a.startswith("--")] or cfg.TICKERS
    tr, days, setups = run(tickers, offline)
    REPORTS.mkdir(exist_ok=True)
    if tr.empty:
        print("\nNo trades found.")
        return
    tr = tr.sort_values(["date", "signal_time", "ticker"])
    tr.to_csv(REPORTS / "trades.csv", index=False)

    names = {"retest": "Your rule: PML break after PDL retest",
             "no_retest": "Reference: PML break, no retest"}
    by_kind = {names[k]: stats(tr[tr["kind"] == k]) for k in names if (tr["kind"] == k).any()}
    by_kind["Both combined"] = stats(tr)
    by_ticker = {tk: stats(g) for tk, g in tr[tr["kind"] == "retest"].groupby("ticker")}

    md = "\n".join([
        "# Backtest summary", "",
        f"- Tickers: {', '.join(tickers)}",
        f"- Period: {tr['date'].min()} to {tr['date'].max()}",
        f"- Ticker-days checked: {days}, days with a signal: {setups}",
        f"- Stop buffer {cfg.STOP_BUFFER_ATR} ATR, target {cfg.TARGET_R}R, "
        f"slippage {cfg.SLIPPAGE_PCT}% per side", "",
        "## By entry type", "", table(by_kind), "",
        "## Your rule, by ticker", "", table(by_ticker), "",
        "R = result as a multiple of the amount risked. +2 = target hit, -1 = stopped out.", ""])
    (REPORTS / "summary.md").write_text(md)
    print("\n" + md)
    import report
    print(f"Saved: {REPORTS / 'summary.md'}, {REPORTS / 'trades.csv'} and {report.build()}")


if __name__ == "__main__":
    main()
