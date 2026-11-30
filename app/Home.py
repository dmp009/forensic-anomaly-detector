from common import ROOT, results, setup, summary  # noqa: I001

import streamlit as st

from app import charts

setup("Overview")
df, s = results(), summary()
rules = s["rules"]

st.title("AI forensic anomaly detector")
st.markdown(
    "Nineteen US companies screened as of **30 June 2024** with Beneish M-Score, Altman Z, accruals and "
    "working-capital days on SEC data as first reported, then read against their own MD&A and earnings releases by "
    "Claude using the project prompt verbatim. Eight later faced accounting allegations, restatements or SEC action; "
    "eleven are large-cap controls. Then the same test on **Wirecard**, as of its last annual report before the "
    "collapse.")

c1, c2, c3, c4 = st.columns(4)
screen = rules["flag_screen"]
c1.metric("Flagged by the screen", f"{len(screen['flagged'])} of {s['n']}")
c1.caption(", ".join(screen["flagged"]))
c2.metric("Lagged sector by >25%", f"{len(screen['flagged_underperformed_by_25pct'])} of {len(screen['flagged'])}")
c2.caption("flagged names, next 12 months")
c3.metric("Excess return, flagged", f"{screen['mean_excess_flagged']:+.1%}")
c3.caption(f"mean; {screen['mean_excess_not_flagged']:+.1%} for the others")
c4.metric("AUC vs later events", f"{s['auc_composite_vs_later_events']:.2f}")
c4.caption(f"LLM composite score; M-Score alone {s['auc_m_score_vs_later_events']:.2f}")

st.plotly_chart(charts.score_vs_return(df), width="stretch")
st.warning(
    "Read the separation with its caveats: the universe was chosen with hindsight; five of the eight later-troubled "
    "names had a restatement, SEC action or short report already public at the screen date (it is in their input); "
    "and the model may recognise the companies despite being told to ignore later events. Nineteen names is a small "
    "sample. The Methodology page has the detail.")

st.markdown("#### Every company")
show = df[["ticker", "name", "later_flagged", "m_score", "z_zone", "composite_risk_score", "gaps", "recommendation",
           "excess_12m", "flag_screen"]].sort_values("composite_risk_score", ascending=False)
st.dataframe(show, hide_index=True, width="stretch", column_config={
    "later_flagged": st.column_config.CheckboxColumn("Later event"),
    "m_score": st.column_config.NumberColumn("M-Score", format="%.2f"),
    "z_zone": "Altman zone", "composite_risk_score": st.column_config.NumberColumn("Composite", format="%.1f"),
    "excess_12m": st.column_config.NumberColumn("Excess 12m", format="percent"),
    "flag_screen": st.column_config.CheckboxColumn("Flagged")})
st.caption(f"Return window {s['window'][0]} to {s['window'][1]}, total return vs the company's sector SPDR. "
           f"Data and code: {ROOT.name}.")
