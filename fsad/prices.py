"""Daily prices from Yahoo Finance: total-return closes for the backtest, and as-traded closes for market value.

yfinance's Close is split-adjusted, while 10-K share counts are as reported at the time, so the as-traded price on a
date is the split-adjusted close times every split ratio that came after it.
"""
from __future__ import annotations

import pandas as pd
import yfinance as yf

from fsad.sec import ROOT, universe

START, END = "2017-01-01", "2025-09-30"


def tickers() -> list[str]:
    u = universe()["companies"]
    return sorted(set(u) | {c[2] for c in u.values()} | {"SPY"})


def download() -> None:
    syms = tickers()
    raw = yf.download(syms, start=START, end=END, auto_adjust=False, progress=False, actions=True)
    total = raw["Adj Close"]
    traded = raw["Close"].copy()
    for t in syms:
        splits = raw["Stock Splits"][t]
        splits = splits[splits > 0]
        for day, ratio in splits.items():
            traded.loc[traded.index < day, t] *= ratio
    total.to_csv(ROOT / "data" / "prices_total_return.csv")
    traded.to_csv(ROOT / "data" / "prices_as_traded.csv")


def load(kind: str = "total_return") -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / f"prices_{kind}.csv", index_col=0, parse_dates=True)


if __name__ == "__main__":  # pragma: no cover - network
    download()
    px = load("as_traded")
    print(px.shape, px.index.min().date(), px.index.max().date())
    print(px.isna().sum()[px.isna().sum() > 0].to_string())
    print(px.loc["2024-01-31":"2024-02-02", ["WMT", "SMCI"]])
