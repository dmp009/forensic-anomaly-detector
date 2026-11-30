"""Did the flags mean anything? Twelve-month total return after the screen date, against each company's sector SPDR.

Flag rules, fixed before any return was looked at:
- quant: the latest fiscal year's Beneish M-Score is above -1.78;
- llm: the model's composite_risk_score is 6 or more;
- screen: either of the two.
Each is scored two ways: forward excess return against the sector ETF, and how well it separates the companies that
later faced accounting allegations or action (config/events.yaml, dated after the screen) from the controls.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import yaml

from fsad import prices
from fsad.ratios import M_THRESHOLD
from fsad.sec import ROOT, universe

LLM_CUTOFF = 6.0
UNDERPERFORM = -0.25


def window_return(px: pd.Series, start: pd.Timestamp, end: pd.Timestamp) -> float:
    """Total return from the first close on or after start to the last close on or before end."""
    s = px.dropna()
    a, b = s.loc[start:], s.loc[:end]
    return float(b.iloc[-1] / a.iloc[0] - 1)


def auc(scores: pd.Series, labels: pd.Series) -> float:
    """Probability that a random later-flagged company scores above a random control (ties count half)."""
    pos, neg = scores[labels], scores[~labels]
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return float(wins / (len(pos) * len(neg)))


def table() -> pd.DataFrame:
    u = universe()
    screen = pd.Timestamp(u["screen_date"])
    start = screen + pd.Timedelta(days=1)
    end = screen + pd.DateOffset(months=u["forward_months"])
    px = prices.load("total_return")
    ratios = pd.read_csv(ROOT / "data" / "ratios.csv")
    rows = []
    for t, (name, _cik, etf, group) in u["companies"].items():
        a = json.loads((ROOT / "outputs" / "analysis" / f"{t}.json").read_text())
        m = ratios.loc[ratios["ticker"] == t, "m_score"].iloc[-1]
        z = ratios.loc[ratios["ticker"] == t, "z_zone"].iloc[-1]
        r, re_ = window_return(px[t], start, end), window_return(px[etf], start, end)
        rows.append({"ticker": t, "name": name, "sector_etf": etf, "later_flagged": group == "flagged_later",
                     "m_score": m, "z_zone": z, "composite_risk_score": float(a["composite_risk_score"]),
                     "recommendation": a["recommendation"], "gaps": len(a["gaps"]),
                     "max_severity": max((g["severity_score"] for g in a["gaps"]), default=np.nan),
                     "return_12m": r, "sector_return_12m": re_, "excess_12m": r - re_})
    df = pd.DataFrame(rows)
    df["flag_quant"] = df["m_score"] > M_THRESHOLD
    df["flag_llm"] = df["composite_risk_score"] >= LLM_CUTOFF
    df["flag_screen"] = df["flag_quant"] | df["flag_llm"]
    return df


def summary(df: pd.DataFrame) -> dict:
    out = {"window": None, "n": len(df), "rules": {}}
    u = universe()
    screen = pd.Timestamp(u["screen_date"])
    out["window"] = [str((screen + pd.Timedelta(days=1)).date()),
                     str((screen + pd.DateOffset(months=u["forward_months"])).date())]
    lab = df["later_flagged"]
    for rule in ("flag_quant", "flag_llm", "flag_screen"):
        f = df[rule]
        out["rules"][rule] = {
            "flagged": df.loc[f, "ticker"].tolist(),
            "mean_excess_flagged": float(df.loc[f, "excess_12m"].mean()) if f.any() else None,
            "mean_excess_not_flagged": float(df.loc[~f, "excess_12m"].mean()) if (~f).any() else None,
            "median_excess_flagged": float(df.loc[f, "excess_12m"].median()) if f.any() else None,
            "median_excess_not_flagged": float(df.loc[~f, "excess_12m"].median()) if (~f).any() else None,
            "flagged_underperformed_by_25pct": df.loc[f & (df["excess_12m"] < UNDERPERFORM), "ticker"].tolist(),
            "precision_vs_later_events": float((f & lab).sum() / f.sum()) if f.any() else None,
            "recall_vs_later_events": float((f & lab).sum() / lab.sum()),
        }
    out["auc_composite_vs_later_events"] = auc(df["composite_risk_score"], lab)
    out["auc_m_score_vs_later_events"] = auc(df["m_score"], lab)
    # robustness: drop the companies whose input already carried a public pre-screen event (restatement, SEC action)
    events = yaml.safe_load((ROOT / "config" / "events.yaml").read_text())
    screen_s = u["screen_date"]
    prior = sorted(t for t, ev in events.items() if isinstance(ev, list) and any(e["date"] <= screen_s for e in ev))
    keep = ~df["ticker"].isin(prior)
    out["companies_with_public_history_at_screen"] = prior
    out["auc_composite_excluding_public_history"] = auc(df.loc[keep, "composite_risk_score"], lab[keep])
    # exploratory, chosen after seeing the scores: how the LLM flag behaves at other cutoffs
    out["llm_cutoff_sensitivity"] = {
        str(c): {"flagged": df.loc[df["composite_risk_score"] >= c, "ticker"].tolist(),
                 "mean_excess_flagged": float(df.loc[df["composite_risk_score"] >= c, "excess_12m"].mean()),
                 "precision": float(lab[df["composite_risk_score"] >= c].mean())}
        for c in (3.0, 4.0, 5.0, 6.0)}
    out["all_underperformed_by_25pct"] = df.loc[df["excess_12m"] < UNDERPERFORM, "ticker"].tolist()
    return out


def run() -> dict:
    df = table()
    (ROOT / "outputs").mkdir(exist_ok=True)
    df.to_csv(ROOT / "outputs" / "screen_results.csv", index=False)
    s = summary(df)
    (ROOT / "outputs" / "backtest_summary.json").write_text(json.dumps(s, indent=1))
    return s


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(run(), indent=1))
