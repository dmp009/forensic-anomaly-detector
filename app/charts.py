"""Pure plotly figure builders (no Streamlit imports). One y-axis per chart."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

# Sober palette shared with .streamlit/config.toml: twenty companies, so no single corporate brand.
BLUE, GOLD, RED, INK, GREY, GRID = "#2558A8", "#B7791F", "#C2362B", "#0B0D10", "#9AA5B4", "#E5E7EB"
_LAYOUT = {
    "margin": {"l": 10, "r": 10, "t": 50, "b": 10},
    "template": "plotly_white",
    "font": {"family": "Inter, Arial, sans-serif", "color": INK, "size": 13},
    "title_x": 0, "title_xanchor": "left", "title_font_size": 16,
    "legend": {"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 1, "xanchor": "right"},
    "xaxis": {"gridcolor": GRID},
    "yaxis": {"gridcolor": GRID},
    "paper_bgcolor": "rgba(0,0,0,0)", "plot_bgcolor": "rgba(0,0,0,0)",
}


def score_vs_return(df: pd.DataFrame) -> go.Figure:
    """Composite risk score against 12-month excess return, later-troubled companies in red."""
    fig = go.Figure()
    for flag, name, color in ((True, "Later faced allegations or action", RED), (False, "Control", BLUE)):
        d = df[df["later_flagged"] == flag].sort_values(["composite_risk_score", "excess_12m"])
        # a label goes below its point when the point just above it shares the same score (SMCI and PLUG)
        near = (d["composite_risk_score"].diff(-1) == 0) & (d["excess_12m"].diff(-1).abs() < 0.15)
        pos = ["bottom center" if n else "top center" for n in near]
        fig.add_trace(go.Scatter(
            x=d["composite_risk_score"], y=d["excess_12m"], mode="markers+text" if flag else "markers", name=name,
            text=d["ticker"],
            textposition=pos, marker={"color": color, "size": 11, "line": {"color": "white", "width": 2}},
            hovertemplate="%{text}<br>Composite %{x:.1f}<br>Excess return %{y:+.1%}<extra></extra>"))
    fig.add_vline(x=6, line={"color": GREY, "dash": "dot"}, annotation_text="pre-set flag at 6",
                  annotation_position="top left")
    fig.add_hline(y=0, line={"color": GREY, "width": 1})
    ctrl = df[~df["later_flagged"]]
    fig.add_annotation(x=ctrl["composite_risk_score"].max(), y=ctrl["excess_12m"].max(), text="11 controls",
                       showarrow=False, xanchor="left", xshift=12, font={"color": BLUE})
    fig.update_layout(title="LLM composite risk score vs 12-month return over the sector ETF", height=460, **_LAYOUT)
    fig.update_xaxes(title="Composite risk score (1-10)", range=[0.5, 7])
    fig.update_yaxes(title="Excess return, Jul 2024 - Jun 2025", tickformat="+.0%")
    return fig


def excess_bars(df: pd.DataFrame) -> go.Figure:
    d = df.sort_values("excess_12m")
    colors = [RED if f else GREY for f in d["flag_screen"]]
    fig = go.Figure(go.Bar(x=d["excess_12m"], y=d["ticker"], orientation="h", marker={"color": colors,
                           "cornerradius": 4}, hovertemplate="%{y}: %{x:+.1%}<extra></extra>"))
    fig.add_vline(x=-0.25, line={"color": GREY, "dash": "dot"}, annotation_text="-25%")
    fig.update_layout(title="12-month excess return vs sector ETF (red: flagged by the screen)",
                      height=max(360, 26 * len(d)), showlegend=False, **_LAYOUT)
    fig.update_xaxes(tickformat="+.0%")
    return fig


def line(r: pd.DataFrame, cols: dict[str, str], title: str, fmt: str = ".2f", threshold: float | None = None,
         threshold_label: str = "") -> go.Figure:
    """One line per metric over fiscal years; an optional horizontal threshold."""
    palette = [BLUE, GOLD, INK]
    fig = go.Figure()
    for (col, label), c in zip(cols.items(), palette, strict=False):
        fig.add_trace(go.Scatter(x=r["fy_end"].astype(str), y=r[col], mode="lines+markers", name=label,
                                 line={"color": c, "width": 2}, marker={"size": 8},
                                 hovertemplate=f"%{{x}}: %{{y:{fmt}}}<extra>{label}</extra>"))
    if threshold is not None:
        fig.add_hline(y=threshold, line={"color": RED, "dash": "dot"}, annotation_text=threshold_label)
    fig.update_layout(title=title, height=340, **_LAYOUT)
    fig.update_yaxes(tickformat=fmt)
    return fig
