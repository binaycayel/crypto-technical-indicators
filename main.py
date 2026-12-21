#!/usr/bin/env python3
"""Crypto Technical Indicators.

Computes SMA, EMA, RSI, MACD, Bollinger Bands and ATR from an OHLC CSV
(date, open, high, low, close, volume) and detects moving-average and
MACD crossover signals. Prints a summary of the latest values.

Part of the Crypto Market Analysis Toolkit. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from dataclasses import dataclass


@dataclass
class Candle:
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


def load_candles(path: str) -> list[Candle]:
    candles: list[Candle] = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            candles.append(
                Candle(
                    date=row["date"],
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row.get("volume") or 0.0),
                )
            )
    if len(candles) < 30:
        raise ValueError("Need at least 30 candles for the default indicators")
    return candles


def sma(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    window_sum = 0.0
    for i, v in enumerate(values):
        window_sum += v
        if i >= period:
            window_sum -= values[i - period]
        if i >= period - 1:
            out[i] = window_sum / period
    return out


def ema(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    k = 2.0 / (period + 1)
    current = sum(values[:period]) / period  # seed with SMA
    out[period - 1] = current
    for i in range(period, len(values)):
        current = values[i] * k + current * (1 - k)
        out[i] = current
    return out


def rsi(closes: list[float], period: int = 14) -> list[float | None]:
    """Wilder's RSI."""
    out: list[float | None] = [None] * len(closes)
    if len(closes) <= period:
        return out
    gains, losses = [], []
    for i in range(1, period + 1):
        delta = closes[i] - closes[i - 1]
        gains.append(max(delta, 0.0))
        losses.append(max(-delta, 0.0))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    out[period] = 100.0 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss)
    for i in range(period + 1, len(closes)):
        delta = closes[i] - closes[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(delta, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-delta, 0.0)) / period
        out[i] = 100.0 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss)
    return out


def macd(
    closes: list[float], fast: int = 12, slow: int = 26, signal: int = 9
) -> tuple[list[float | None], list[float | None], list[float | None]]:
    ema_fast, ema_slow = ema(closes, fast), ema(closes, slow)
    line: list[float | None] = [
        (f - s) if (f is not None and s is not None) else None
        for f, s in zip(ema_fast, ema_slow)
    ]
    defined = [v for v in line if v is not None]
    signal_defined = ema(defined, signal)
    signal_line: list[float | None] = [None] * len(closes)
    offset = len(closes) - len(defined)
    for i, v in enumerate(signal_defined):
        signal_line[offset + i] = v
    histogram = [
        (m - s) if (m is not None and s is not None) else None
        for m, s in zip(line, signal_line)
    ]
    return line, signal_line, histogram


def bollinger(
    closes: list[float], period: int = 20, num_std: float = 2.0
) -> tuple[list[float | None], list[float | None], list[float | None]]:
    middle = sma(closes, period)
    upper: list[float | None] = [None] * len(closes)
    lower: list[float | None] = [None] * len(closes)
    for i in range(period - 1, len(closes)):
        window = closes[i - period + 1 : i + 1]
        mean = middle[i]
        variance = sum((x - mean) ** 2 for x in window) / period
        std = variance ** 0.5
        upper[i] = mean + num_std * std
        lower[i] = mean - num_std * std
    return upper, middle, lower


def atr(candles: list[Candle], period: int = 14) -> list[float | None]:
    """Wilder's Average True Range."""
    out: list[float | None] = [None] * len(candles)
    if len(candles) <= period:
        return out
    true_ranges = []
    for i in range(1, len(candles)):
        c, prev = candles[i], candles[i - 1]
        true_ranges.append(
            max(c.high - c.low, abs(c.high - prev.close), abs(c.low - prev.close))
        )
    current = sum(true_ranges[:period]) / period
    out[period] = current
    for i in range(period, len(true_ranges)):
        current = (current * (period - 1) + true_ranges[i]) / period
        out[i + 1] = current
    return out


def crossovers(
    fast: list[float | None], slow: list[float | None], dates: list[str]
) -> list[dict]:
    """Bullish/bearish crossover events between two series."""
    events = []
    for i in range(1, len(fast)):
        if None in (fast[i - 1], slow[i - 1], fast[i], slow[i]):
            continue
        if fast[i - 1] <= slow[i - 1] and fast[i] > slow[i]:
            events.append({"date": dates[i], "type": "bullish", "index": i})
        elif fast[i - 1] >= slow[i - 1] and fast[i] < slow[i]:
            events.append({"date": dates[i], "type": "bearish", "index": i})
    return events


def summarize(candles: list[Candle]) -> dict:
    closes = [c.close for c in candles]
    dates = [c.date for c in candles]
    sma20, sma50 = sma(closes, 20), sma(closes, 50)
    ema12 = ema(closes, 12)
    rsi14 = rsi(closes, 14)
    macd_line, signal_line, hist = macd(closes)
    bb_upper, bb_mid, bb_lower = bollinger(closes)
    atr14 = atr(candles, 14)
    last = -1
    rsi_now = rsi14[last]
    return {
        "candles": len(candles),
        "last_date": dates[last],
        "close": closes[last],
        "sma20": sma20[last],
        "sma50": sma50[last],
        "ema12": ema12[last],
        "rsi14": rsi_now,
        "rsi_state": (
            "overbought" if rsi_now and rsi_now >= 70
            else "oversold" if rsi_now and rsi_now <= 30
            else "neutral"
        ),
        "macd": macd_line[last],
        "macd_signal": signal_line[last],
        "macd_histogram": hist[last],
        "bollinger_upper": bb_upper[last],
        "bollinger_middle": bb_mid[last],
        "bollinger_lower": bb_lower[last],
        "atr14": atr14[last],
        "trend": "up" if (sma20[last] or 0) > (sma50[last] or 0) else "down",
        "sma_crossovers": crossovers(sma20, sma50, dates)[-5:],
        "macd_crossovers": crossovers(macd_line, signal_line, dates)[-5:],
    }


def format_text(s: dict) -> str:
    def fmt(v, digits=2):
        return f"{v:,.{digits}f}" if isinstance(v, (int, float)) else "n/a"

    lines = [
        "=== Technical Indicators Summary ===",
        f"Candles: {s['candles']}  Last: {s['last_date']}  Close: {fmt(s['close'])}",
        f"Trend (SMA20 vs SMA50): {s['trend']}",
        f"SMA20 {fmt(s['sma20'])} | SMA50 {fmt(s['sma50'])} | EMA12 {fmt(s['ema12'])}",
        f"RSI14 {fmt(s['rsi14'])} ({s['rsi_state']}) | ATR14 {fmt(s['atr14'])}",
        f"MACD {fmt(s['macd'])} | Signal {fmt(s['macd_signal'])} | "
        f"Histogram {fmt(s['macd_histogram'])}",
        f"Bollinger: lower {fmt(s['bollinger_lower'])} | mid "
        f"{fmt(s['bollinger_middle'])} | upper {fmt(s['bollinger_upper'])}",
        "",
        "Recent SMA20/50 crossovers:",
    ]
    lines += [f"  {e['date']}  {e['type']}" for e in s["sma_crossovers"]] or ["  none"]
    lines.append("Recent MACD crossovers:")
    lines += [f"  {e['date']}  {e['type']}" for e in s["macd_crossovers"]] or ["  none"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Technical indicators from OHLC CSV.")
    parser.add_argument("--file", default=os.path.join(here, "ohlc.csv"))
    args = parser.parse_args(argv)
    print(format_text(summarize(load_candles(args.file))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
