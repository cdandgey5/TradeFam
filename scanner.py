"""Live signal scanner.   Run:  python scanner.py     Stop: Ctrl+C

Checks every ticker shortly after each 5-minute candle closes and prints an
alert (with a beep) when PML breaks after a PDL retest. It never places orders.
Signals are also appended to reports/live_signals.csv.

Optional Telegram alerts: set environment variables TELEGRAM_BOT_TOKEN and
TELEGRAM_CHAT_ID before starting.
"""
import csv
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

import config as cfg
from tradefam import data, strategy

NY = ZoneInfo("America/New_York")
LOG = Path(__file__).resolve().parent / "reports" / "live_signals.csv"


def telegram(text: str):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return
    try:
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=json.dumps({"chat_id": chat, "text": text}).encode(),
            headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:  # an alert failure must not stop the scanner
        print(f"  (Telegram failed: {e})")


def alert(sig: strategy.Signal):
    text = (f"SHORT {sig.ticker} - PML broken after PDL retest at {sig.retest_time}\n"
            f"  candle {sig.time:%H:%M}  price {sig.price:.2f}\n"
            f"  stop {sig.stop:.2f}  target {sig.target:.2f}\n"
            f"  PDL {sig.pdl:.2f}  PML {sig.pml:.2f}")
    print("\a\n" + "=" * 46 + "\n" + text + "\n" + "=" * 46)
    telegram(text)
    LOG.parent.mkdir(exist_ok=True)
    new = not LOG.exists()
    with LOG.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sig.as_dict()))
        if new:
            w.writeheader()
        w.writerow(sig.as_dict())


def scan(seen: set):
    now = datetime.now(NY)
    for tk in cfg.TICKERS:
        try:
            raw = data.download(tk, period="5d")
        except Exception as e:
            print(f"  {tk}: data error ({e})")
            continue
        if raw.empty:
            continue
        raw = raw[raw.index + pd.Timedelta(minutes=5) <= now]  # finished candles only
        df = strategy.prepare(raw)
        for sig in strategy.find_signals(df, now.date(), tk):
            if sig.kind != "retest":
                continue
            key = (tk, sig.kind, now.date())
            if key not in seen:
                seen.add(key)
                alert(sig)


def next_run(now: datetime) -> datetime:
    base = now.replace(second=0, microsecond=0)
    base += timedelta(minutes=5 - base.minute % 5)
    return base + timedelta(seconds=cfg.SCAN_DELAY_SECONDS)


def main():
    start = strategy.OPEN
    end = strategy.WINDOW_END
    seen: set = set()
    print(f"Scanner running for {', '.join(cfg.TICKERS)}")
    print(f"Active {start:%H:%M}-{end:%H:%M} New York time, Mon-Fri. Ctrl+C to stop.")
    while True:
        now = datetime.now(NY)
        active = now.weekday() < 5 and start <= now.time() <= (
            datetime.combine(now.date(), end) + timedelta(minutes=1)).time()
        if active:
            print(f"[{now:%H:%M:%S}] scanning...")
            scan(seen)
        else:
            print(f"[{now:%H:%M:%S}] outside entry window, waiting")
        wait = (next_run(datetime.now(NY)) - datetime.now(NY)).total_seconds()
        time.sleep(max(wait, 1) if active or wait < 300 else 300)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
