from common import results, setup, summary  # noqa: I001

import pandas as pd
import streamlit as st

from app import charts

setup("Backtest")
df, s = results(), summary()
st.title("Backtest")
st.markdown(f"Total return from {s['window'][0]} to {s['window'][1]} against each company's sector SPDR ETF. "
            "Flag rules were fixed before any return was looked at.")
st.plotly_chart(charts.excess_bars(df), width="stretch")

cols = {}
for rule, label in (("flag_quant", "Quant: M-Score > -1.78"), ("flag_llm", "LLM: composite >= 6"),
                    ("flag_screen", "Screen: either")):
    v = s["rules"][rule]
    cols[label] = {"Flagged": ", ".join(v["flagged"]),
                   "Mean excess return, flagged": f"{v['mean_excess_flagged']:+.1%}",
                   "Mean excess return, others": f"{v['mean_excess_not_flagged']:+.1%}",
                   "Flagged and lagged sector by >25%": ", ".join(v["flagged_underperformed_by_25pct"]),
                   "Precision vs later events": f"{v['precision_vs_later_events']:.0%}",
                   "Recall vs later events": f"{v['recall_vs_later_events']:.0%}"}
st.dataframe(pd.DataFrame(cols), width="stretch")

st.markdown("#### Exploratory: other LLM cutoffs (chosen after seeing the scores)")
sens = pd.DataFrame([{"Cutoff": k, "Flagged": ", ".join(v["flagged"]), "Mean excess, flagged": v["mean_excess_flagged"],
                      "Precision": v["precision"]} for k, v in s["llm_cutoff_sensitivity"].items()])
st.dataframe(sens, hide_index=True, width="stretch", column_config={
    "Mean excess, flagged": st.column_config.NumberColumn(format="percent"),
    "Precision": st.column_config.NumberColumn(format="percent")})
st.caption(f"AUC of the composite score excluding companies with public history at the screen "
           f"({', '.join(s['companies_with_public_history_at_screen'])}): "
           f"{s['auc_composite_excluding_public_history']:.2f}. A lower cutoff catches more later-troubled names but "
           "also Carvana, which outperformed its sector by over 150%: a forensic flag is not a return forecast.")
