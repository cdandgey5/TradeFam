"""All settings in one place. Change values here, nothing else needs editing."""

TICKERS = ["SPY", "QQQ", "TSLA", "NVDA", "AAPL", "AMD", "META"]

# --- Session times (New York time) ---
PREMARKET_START = "04:00"
RTH_OPEN = "09:30"
RTH_CLOSE = "16:00"
ENTRY_WINDOW_END = "11:00"   # no new entries after this
FLAT_TIME = "15:55"          # open trades are closed here

# --- Trigger values ---
TOUCH_TOLERANCE_PCT = 0.10   # PDL retest: a candle high must come within 0.10% of PDL
ATR_PERIOD = 14              # 5-min ATR, regular session bars only

# --- Stop loss ---
STOP_BUFFER_ATR = 0.25       # stop = swing/candle high + 0.25 x ATR
MIN_RISK_ATR = 0.50          # stop is never closer than 0.5 x ATR from entry
SWING_LOOKBACK_BARS = 3      # stop above the highest high of the last 3 bars

# --- Target ---
TARGET_R = 2.0               # take profit at 2x the risk

# --- Backtest realism ---
SLIPPAGE_PCT = 0.02          # cost per side, % of price

# --- Live scanner ---
SCAN_DELAY_SECONDS = 20      # wait this long after each 5-min close before checking
