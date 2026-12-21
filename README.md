# Crypto Technical Indicators

Part of the **Crypto Market Analysis Toolkit** — dependency-free Python
programs for analyzing crypto markets (standard library only).

Computes SMA(20/50), EMA(12), Wilder's RSI(14), MACD(12,26,9), Bollinger
Bands(20, 2σ) and Wilder's ATR(14) from an OHLC CSV, detects SMA and MACD
crossover signals, and prints a latest-values summary with trend and
RSI state (overbought / oversold / neutral).

## Usage

```bash
python3 main.py                 # uses bundled ohlc.csv
python3 main.py --file btc.csv  # date,open,high,low,close,volume
```

## Tests

```bash
python3 -m unittest test_main -v
```
