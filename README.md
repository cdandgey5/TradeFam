# TradeFam

Signal tool for one short setup on 5-minute candles. It alerts; it never places orders.

## The rule

- **PDL** = previous day's regular-session low. **PML** = today's pre-market low.
- Setup is valid when PML is below PDL and the 9:30 open is below PDL.
- **PDL retest:** after the pre-market low is made, a candle high comes back within 0.10% of PDL
  (in pre-market or after the open).
- **Entry:** short when the first candle after that closes below PML.
- Stop: above the swing high plus 0.25 x ATR. Target: 2x the risk.
- Entries 9:30-11:00 New York time only. Open trades close at 15:55.

Every number above lives in `config.py`.

## Setup (once)

1. Install Python 3.10+ from python.org (on Windows tick "Add Python to PATH").
2. Download this repo and open a terminal in its folder.
3. Run `pip install -r requirements.txt`

No account, API key or subscription is needed. Data comes from Yahoo Finance.

## Backtest

```
python backtest.py              # all tickers in config.py
python backtest.py SPY NVDA     # only these
python backtest.py --offline    # reuse saved data, no download
```

Results go to `reports/report.html` (charts, open it in any browser),
`reports/summary.md` and `reports/trades.csv`.
Yahoo only gives about 60 days of 5-minute candles. Each run saves them in
`data/`, so running the backtest every week or two builds a longer history.

## Live scanner

```
python scanner.py
```

Start it before 9:30 New York time and leave the window open. It checks about
20 seconds after each 5-minute candle closes, beeps and prints entry, stop and
target. Signals are logged to `reports/live_signals.csv`. Stop with Ctrl+C.

Optional phone alerts: create a Telegram bot with @BotFather, then set
`TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` as environment variables.

## Files

| File | Purpose |
|---|---|
| `config.py` | Tickers and all trigger, stop and target values |
| `tradefam/strategy.py` | The rule and the trade simulation |
| `tradefam/data.py` | Yahoo download and local cache |
| `backtest.py` | Historical test |
| `scanner.py` | Live alerts |
| `tests/` | Rule checks (`python -m pytest`) |
