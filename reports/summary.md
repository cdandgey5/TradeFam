# Backtest summary

- Tickers: SPY, QQQ, TSLA, NVDA, AAPL, AMD, META
- Period: 2026-09-08 to 2026-11-25
- Ticker-days checked: 413, days with a signal: 59
- Stop buffer 0.25 ATR, target 2.0R, slippage 0.02% per side

## By entry type

| group | trades | win % | avg R | total R | profit factor | max drawdown R |
|---|---|---|---|---|---|---|
| Your rule: PML break after PDL retest | 25 | 40 | 0.13 | 3.3 | 1.24 | 4.5 |
| Reference: PML break, no retest | 34 | 32.4 | -0.32 | -10.8 | 0.56 | 14.6 |
| Both combined | 59 | 35.6 | -0.13 | -7.5 | 0.8 | 11.5 |

## Your rule, by ticker

| group | trades | win % | avg R | total R | profit factor | max drawdown R |
|---|---|---|---|---|---|---|
| AAPL | 3 | 0 | -0.71 | -2.1 | 0 | 2.1 |
| AMD | 1 | 100 | 1.95 | 2 | inf | 0 |
| META | 1 | 0 | -1.03 | -1 | 0 | 1 |
| NVDA | 4 | 50 | 0.69 | 2.8 | 3.54 | 1 |
| QQQ | 7 | 42.9 | 0.22 | 1.6 | 1.37 | 2.1 |
| SPY | 5 | 60 | 0.31 | 1.5 | 1.66 | 2.3 |
| TSLA | 4 | 25 | -0.34 | -1.4 | 0.51 | 2.8 |

R = result as a multiple of the amount risked. +2 = target hit, -1 = stopped out.
