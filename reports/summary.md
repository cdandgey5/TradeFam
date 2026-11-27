# Backtest summary

- Tickers: SPY, QQQ, TSLA, NVDA, AAPL, AMD, META
- Period: 2026-09-08 to 2026-11-25
- Ticker-days checked: 413, days with a signal: 74
- Stop buffer 0.25 ATR, target 2.0R, slippage 0.02% per side

## By entry type

| group | trades | win % | avg R | total R | profit factor | max drawdown R |
|---|---|---|---|---|---|---|
| A - retest rejection | 37 | 32.4 | -0.31 | -11.3 | 0.6 | 16.5 |
| B - breakdown | 58 | 37.9 | -0.08 | -4.5 | 0.87 | 10.6 |
| A + B combined | 95 | 35.8 | -0.17 | -15.8 | 0.75 | 25.8 |

## By ticker and entry type

| group | trades | win % | avg R | total R | profit factor | max drawdown R |
|---|---|---|---|---|---|---|
| AAPL / A | 4 | 0 | -1.1 | -4.4 | 0 | 4.4 |
| AAPL / B | 4 | 25 | -0.25 | -1 | 0.54 | 1.1 |
| AMD / A | 3 | 66.7 | 0.47 | 1.4 | 2.36 | 1 |
| AMD / B | 9 | 44.4 | -0.03 | -0.3 | 0.95 | 3.1 |
| META / A | 6 | 16.7 | -0.55 | -3.3 | 0.37 | 3.3 |
| META / B | 3 | 33.3 | -0.58 | -1.8 | 0.15 | 2.1 |
| NVDA / A | 6 | 50 | 0.09 | 0.5 | 1.16 | 3.4 |
| NVDA / B | 12 | 41.7 | 0.16 | 1.9 | 1.29 | 3.3 |
| QQQ / A | 4 | 25 | -0.41 | -1.6 | 0.54 | 3.5 |
| QQQ / B | 12 | 41.7 | 0.11 | 1.3 | 1.18 | 2.4 |
| SPY / A | 6 | 33.3 | -0.26 | -1.6 | 0.69 | 5.1 |
| SPY / B | 8 | 37.5 | -0.27 | -2.1 | 0.65 | 2.9 |
| TSLA / A | 8 | 37.5 | -0.29 | -2.3 | 0.57 | 4.3 |
| TSLA / B | 10 | 30 | -0.26 | -2.6 | 0.59 | 5 |

R = result as a multiple of the amount risked. +2 = target hit, -1 = stopped out.
