"""Forensic ratios on the first-reported panel: Beneish M-Score, Altman Z-Score, accruals and working-capital days.

Formulas and thresholds (sources in docs/methodology.md):
- Beneish (1999) eight-variable M-Score; M > -1.78 flags a likely manipulator. A component whose inputs are missing is
  set to 1.0 (no change), the usual convention, and named in `imputed`. The year-over-year indices need consecutive
  fiscal years: a gap over 400 days (e.l.f.'s change of fiscal year end) leaves that year's M-Score blank.
  Two adaptations, both named in `imputed` when they bite: AQI counts operating-lease right-of-use assets as hard
  assets (Beneish predates ASC 842, and adopting it would otherwise read as a jump in soft assets), and the
  revenue-based indices are undefined when revenue or gross margin is zero or negative (Plug Power's 2020 revenue was
  negative after warrant charges), so they are set to 1.0 rather than read as extreme values.
- Altman (1968) Z-Score with market value of equity: below 1.81 distress, 1.81-2.99 grey, above 2.99 safe.
- Sloan accruals = (net income - operating cash flow) / average total assets.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

M_THRESHOLD = -1.78
BENEISH = {"const": -4.84, "dsri": 0.920, "gmi": 0.528, "aqi": 0.404, "sgi": 0.892, "depi": 0.115, "sgai": -0.172,
           "tata": 4.679, "lvgi": -0.327}
REVISED = ["revenue", "cogs", "receivables", "inventory", "assets", "liabilities", "net_income", "cfo",
           "retained_earnings", "equity"]


def _fill(p: pd.DataFrame) -> pd.DataFrame:
    """Derived inputs where a company does not tag the total directly."""
    p = p.copy()
    p["sga"] = p["sga"].fillna(p["selling_marketing"] + p["general_admin"])
    p["liabilities"] = p["liabilities"].fillna(p["liabilities_and_equity"] - p["equity"])
    p["rou_assets"] = p["rou_assets"].fillna(0.0)  # before ASC 842 there were none on the balance sheet
    p["lt_debt"] = p["lt_debt"].fillna(0.0)  # untagged long-term debt is taken as none (Lovesac carries none)
    interest = p["interest_expense"].fillna(0.0)
    p["ebit"] = p["ebit"].fillna(p["pretax"] + interest).fillna(p["net_income"] + p["income_tax"] + interest)
    return p


def _ratio(a, b):
    return a / b.replace(0, np.nan)


def beneish(cur: pd.Series, prev: pd.Series) -> tuple[dict, list[str]]:
    """The eight indices for one year against the prior year, with the names of those imputed as 1.0."""
    gm = lambda r: (r["revenue"] - r["cogs"]) / r["revenue"]  # noqa: E731
    aq = lambda r: 1 - (r["current_assets"] + r["ppe"] + r["rou_assets"]) / r["assets"]  # noqa: E731
    dep = lambda r: r["depreciation"] / (r["depreciation"] + r["ppe"])  # noqa: E731
    lev = lambda r: (r["current_liabilities"] + r["lt_debt"]) / r["assets"]  # noqa: E731
    idx = {
        "dsri": (cur["receivables"] / cur["revenue"]) / (prev["receivables"] / prev["revenue"]),
        "gmi": gm(prev) / gm(cur),
        "aqi": aq(cur) / aq(prev),
        "sgi": cur["revenue"] / prev["revenue"],
        "depi": dep(prev) / dep(cur),
        "sgai": (cur["sga"] / cur["revenue"]) / (prev["sga"] / prev["revenue"]),
        "lvgi": lev(cur) / lev(prev),
        "tata": (cur["net_income"] - cur["cfo"]) / cur["assets"],
    }
    if min(cur["revenue"], prev["revenue"]) <= 0:
        idx.update(dsri=np.nan, sgi=np.nan, sgai=np.nan, gmi=np.nan)
    elif min(gm(cur), gm(prev)) <= 0:
        idx["gmi"] = np.nan
    imputed = [k for k, v in idx.items() if not np.isfinite(v)]
    for k in imputed:
        idx[k] = 0.0 if k == "tata" else 1.0
    return {k: float(v) for k, v in idx.items()}, imputed


def m_score(idx: dict) -> float:
    return BENEISH["const"] + sum(BENEISH[k] * v for k, v in idx.items())


def altman_z(r: pd.Series, mve: float) -> float:
    ta = r["assets"]
    return (1.2 * (r["current_assets"] - r["current_liabilities"]) / ta + 1.4 * r["retained_earnings"] / ta
            + 3.3 * r["ebit"] / ta + 0.6 * mve / r["liabilities"] + 1.0 * r["revenue"] / ta)


def z_zone(z: float) -> str:
    if not np.isfinite(z):
        return "n/a"
    return "distress" if z < 1.81 else "grey" if z <= 2.99 else "safe"


def price_on(px: pd.Series, day) -> float:
    s = px.loc[: pd.Timestamp(day)].dropna()
    return float(s.iloc[-1]) if len(s) else np.nan


def revisions(r: pd.Series) -> dict:
    """Relative change from first reported to as-known-on-the-screen-date, where it exceeds 0.5%."""
    out = {}
    for c in REVISED:
        a, b = r.get(c), r.get(f"{c}__latest")
        if pd.notna(a) and pd.notna(b) and a and abs(b / a - 1) > 0.005:
            out[c] = round(float(b / a - 1), 4)
    return out


def company_ratios(p: pd.DataFrame, px: pd.Series) -> pd.DataFrame:
    p = _fill(p.sort_values("fy_end").reset_index(drop=True))
    rows = []
    for i in range(1, len(p)):
        cur, prev = p.iloc[i], p.iloc[i - 1]
        gap = (pd.Timestamp(cur["fy_end"]) - pd.Timestamp(prev["fy_end"])).days
        idx, imputed = beneish(cur, prev)
        m = m_score(idx) if gap <= 400 else np.nan
        mve = cur["shares"] * price_on(px, cur["fy_end"]) if pd.notna(cur.get("shares")) else np.nan
        z = altman_z(cur, mve)
        rev, cogs = cur["revenue"], cur["cogs"]
        rows.append({
            "fy_end": cur["fy_end"], "filed": cur["filed"], "revenue": rev,
            "revenue_growth": rev / prev["revenue"] - 1,
            "gross_margin": (rev - cogs) / rev, "sga_pct_revenue": _ratio(cur["sga"], pd.Series([rev]))[0],
            "dso": cur["receivables"] / rev * 365, "dio": cur["inventory"] / cogs * 365,
            "dpo": cur["payables"] / cogs * 365,
            "accruals_ratio": (cur["net_income"] - cur["cfo"]) / ((cur["assets"] + prev["assets"]) / 2),
            "cash_conversion": cur["cfo"] / cur["net_income"] if cur["net_income"] else np.nan,
            "net_income": cur["net_income"], "cfo": cur["cfo"],
            **{f"beneish_{k}": v for k, v in idx.items()}, "m_score": m,
            "m_flag": bool(m > M_THRESHOLD) if np.isfinite(m) else None,
            "imputed": ",".join(imputed) if gap <= 400 else "prior year not consecutive",
            "market_value_equity": mve, "altman_z": z, "z_zone": z_zone(z),
            "revisions_first_vs_screen": revisions(cur),
        })
    return pd.DataFrame(rows)


def build(panel: pd.DataFrame, px: pd.DataFrame, n_years: int = 5) -> pd.DataFrame:
    out = []
    for t, g in panel.groupby("ticker", sort=False):
        r = company_ratios(g, px[t]).tail(n_years)
        r.insert(0, "ticker", t)
        out.append(r)
    return pd.concat(out, ignore_index=True)
