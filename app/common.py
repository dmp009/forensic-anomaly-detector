"""Shared helpers for the Streamlit pages. Reads the committed data and outputs: no network, no API key."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from app import charts
from fsad.inputs import ROWS, _fmt
from fsad.ratios import M_THRESHOLD
from fsad.sec import universe

PATTERN_LABEL = {"none_yet": "No pattern yet"}


def setup(title: str) -> None:
    st.set_page_config(page_title=f"Forensic anomaly detector - {title}", page_icon=":material/policy:",
                       layout="wide")


@st.cache_data
def results() -> pd.DataFrame:
    return pd.read_csv(ROOT / "outputs" / "screen_results.csv")


@st.cache_data
def summary() -> dict:
    return json.loads((ROOT / "outputs" / "backtest_summary.json").read_text())


@st.cache_data
def ratios(ticker: str) -> pd.DataFrame:
    if ticker == "WDI":
        return pd.read_csv(ROOT / "data" / "wirecard_ratios.csv")
    r = pd.read_csv(ROOT / "data" / "ratios.csv")
    return r[r["ticker"] == ticker].reset_index(drop=True)


@st.cache_data
def analysis(ticker: str) -> dict:
    return json.loads((ROOT / "outputs" / "analysis" / f"{ticker}.json").read_text())


@st.cache_data
def doc_urls(ticker: str) -> dict[str, str]:
    """Paragraph ref -> source URL, so each quote links to its filing."""
    docs = json.loads((ROOT / "data" / "mdna" / f"{ticker}.json").read_text())
    return {f"D{i}.P{j}": d["url"] for i, d in enumerate(docs, 1) for j in range(1, len(d["paragraphs"]) + 1)}


def names() -> dict[str, str]:
    return {t: c[0] for t, c in universe()["companies"].items()}


def panel_frame(r: pd.DataFrame, currency: str = "$") -> pd.DataFrame:
    rows = {label.replace("($M)", f"({currency}M)"): [_fmt(v, fmt, col) for v in r[col]] for col, label, fmt in ROWS}
    return pd.DataFrame(rows, index=[f"FY {d[:7]}" for d in r["fy_end"].astype(str)]).T


def company_view(ticker: str, currency: str = "$") -> None:
    """Panel, trend charts and the model's gaps and verdict for one company."""
    r, a = ratios(ticker), analysis(ticker)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Composite risk (1-10)", f"{a['composite_risk_score']:.1f}")
    c2.metric("Recommendation", a["recommendation"].upper())
    c3.metric("Latest M-Score", f"{r['m_score'].iloc[-1]:.2f}", help=f"Flag above {M_THRESHOLD}")
    c4.metric("Latest Altman Z", f"{r['altman_z'].iloc[-1]:.2f}")
    c4.caption(f"{r['z_zone'].iloc[-1]} zone")
    st.markdown("#### Short thesis or pass")
    st.info(a["short_thesis_or_pass"])

    st.markdown(f"#### Narrative-versus-numbers gaps ({len(a['gaps'])})")
    if not a["gaps"]:
        st.caption("The model found no inconsistency it could support with the evidence.")
    urls = doc_urls(ticker)
    for g in sorted(a["gaps"], key=lambda g: -g["severity_score"]):
        c = g["contradictory_management_claim"]
        pattern = PATTERN_LABEL.get(g["fraud_pattern_match"], g["fraud_pattern_match"].replace("_", " ").capitalize())
        with st.container(border=True):
            st.markdown(f"**{g['gap_id']} · severity {g['severity_score']:.1f}/10 · {pattern}**")
            st.markdown(f"**Numbers:** {g['metric_trend']}")
            st.markdown(f"**Management said:** “{c['quote']}” — {c['context']}  \n"
                        f"[{c['source']}, {c['date']}]({urls.get(c.get('ref'), '#')})")
            st.markdown(f"**Diligence step:** {g['recommended_diligence_step']}")

    st.markdown("#### Ratio panel (as first reported)")
    st.dataframe(panel_frame(r, currency), width="stretch")
    left, right = st.columns(2)
    left.plotly_chart(charts.line(r, {"m_score": "M-Score"}, "Beneish M-Score", threshold=M_THRESHOLD,
                               threshold_label=f"flag {M_THRESHOLD}"), width="stretch")
    right.plotly_chart(charts.line(r, {"dso": "DSO", "dio": "DIO", "dpo": "DPO"}, "Working-capital days", ".0f"),
                    width="stretch")
    st.caption(f"Amounts in {currency}. Sources and formulas on the Methodology page.")
