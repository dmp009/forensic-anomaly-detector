"""The two inputs the prompt names, rendered as one document per company: the ratio panel with restatement history,
and the management commentary with paragraph ids the model cites. Nothing dated after the screen date goes in."""
from __future__ import annotations

import ast
import json
import re

import pandas as pd
import yaml

from fsad import mdna
from fsad.ratios import M_THRESHOLD
from fsad.sec import ROOT, universe

OUT = ROOT / "data" / "inputs"
ROWS = [  # (column, label, format)
    ("revenue", "Revenue ($M)", "{:,.0f}"), ("revenue_growth", "Revenue growth", "{:+.1%}"),
    ("gross_margin", "Gross margin", "{:.1%}"), ("sga_pct_revenue", "SG&A % revenue", "{:.1%}"),
    ("dso", "DSO (days)", "{:.0f}"), ("dio", "DIO (days)", "{:.0f}"), ("dpo", "DPO (days)", "{:.0f}"),
    ("accruals_ratio", "Accruals ratio (NI-CFO)/avg TA", "{:+.3f}"),
    ("cash_conversion", "Cash conversion CFO/NI", "{:.2f}"),
    ("net_income", "Net income ($M)", "{:,.0f}"), ("cfo", "Operating cash flow ($M)", "{:,.0f}"),
    ("beneish_dsri", "Beneish DSRI", "{:.2f}"), ("beneish_gmi", "Beneish GMI", "{:.2f}"),
    ("beneish_aqi", "Beneish AQI", "{:.2f}"), ("beneish_sgi", "Beneish SGI", "{:.2f}"),
    ("beneish_depi", "Beneish DEPI", "{:.2f}"), ("beneish_sgai", "Beneish SGAI", "{:.2f}"),
    ("beneish_lvgi", "Beneish LVGI", "{:.2f}"), ("beneish_tata", "Beneish TATA", "{:+.3f}"),
    ("m_score", f"Beneish M-Score (flag > {M_THRESHOLD})", "{:.2f}"), ("altman_z", "Altman Z-Score", "{:.2f}"),
    ("z_zone", "Altman zone", "{}"),
]
MILLIONS = {"revenue", "net_income", "cfo"}


def _fmt(v, fmt: str, col: str) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "n/a"
    return fmt.format(v / 1e6 if col in MILLIONS else v)


def panel_table(r: pd.DataFrame) -> str:
    head = "| Metric | " + " | ".join(f"FY ended {d}" for d in r["fy_end"]) + " |"
    lines = [head, "|---|" + "---:|" * len(r)]
    for col, label, fmt in ROWS:
        lines.append(f"| {label} | " + " | ".join(_fmt(v, fmt, col) for v in r[col]) + " |")
    return "\n".join(lines)


def history(ticker: str, r: pd.DataFrame, panel: pd.DataFrame, screen: str) -> list[str]:
    """Restatement history as known on the screen date: 10-K/A filings, revised figures, public events."""
    out = []
    n_amend = int(panel.loc[panel["ticker"] == ticker, "amendments_by_screen"].iloc[0])
    out.append(f"10-K/A amendments filed by {screen}: {n_amend}.")
    for _, row in r.iterrows():
        rev = row["revisions_first_vs_screen"]
        rev = ast.literal_eval(rev) if isinstance(rev, str) else rev
        if rev:
            out.append(f"FY ended {row['fy_end']}: later filings by {screen} changed first-reported "
                       + ", ".join(f"{k} by {v:+.1%}" for k, v in rev.items())
                       + " (restatement or reclassification; the filings say which).")
        if isinstance(row["imputed"], str) and row["imputed"]:
            out.append(f"FY ended {row['fy_end']}: Beneish indices set to neutral for lack of valid inputs: "
                       f"{row['imputed']}.")
    events = yaml.safe_load((ROOT / "config" / "events.yaml").read_text()).get(ticker, [])
    for e in events:
        if e["date"] <= screen:
            known = not any(d > screen for d in re.findall(r"\d{4}-\d{2}-\d{2}", e["outcome"])) and not any(
                y > screen[:4] for y in re.findall(r"\b20\d\d\b", e["outcome"]))
            outcome = f" Outcome: {e['outcome']}" if known else ""  # an outcome dated after the screen is withheld
            src = e["sources"][0] if known else "company filings and press coverage"  # the URL itself may be later
            out.append(f"{e['date']}: {e['description']}{outcome} Source: {src}")
    return out


def commentary(docs: list[dict]) -> str:
    parts = []
    for i, d in enumerate(docs, 1):
        parts.append(f"### [D{i}] {d['source']} — filed {d['filed']}\n{d['url']}\n")
        parts += [f"[D{i}.P{j}] {p}\n" for j, p in enumerate(d["paragraphs"], 1)]
    return "\n".join(parts)


PANEL_HEAD = "Five-year quantitative ratio panel (XBRL values as first reported)"
TEXT_HEAD = ("Management commentary: MD&A and earnings releases (transcripts not available; the release is "
             "management's own text for the same quarter)")


def render(name: str, ticker: str, screen: str, table: str, hist: list[str], docs: list[dict], note: str = "",
           panel_head: str = PANEL_HEAD, text_head: str = TEXT_HEAD) -> str:
    return (f"# {name} ({ticker}): forensic screen as of {screen}\n\n{note}## (1) {panel_head}\n\n"
            f"{table}\n\n## Restatement history\n\n" + "\n".join(f"- {h}" for h in hist)
            + f"\n\n## (2) {text_head}\n\n" + commentary(docs))


def build() -> None:
    u = universe()
    screen = u["screen_date"]
    panel = pd.read_csv(ROOT / "data" / "panel.csv")
    ratios = pd.read_csv(ROOT / "data" / "ratios.csv")
    OUT.mkdir(parents=True, exist_ok=True)
    for ticker, (name, *_rest) in u["companies"].items():
        r = ratios[ratios["ticker"] == ticker].reset_index(drop=True)
        text = render(name, ticker, screen, panel_table(r), history(ticker, r, panel, screen), mdna.load(ticker))
        (OUT / f"{ticker}.md").write_text(text)
        print(ticker, len(text.split()), "words")


def refs(ticker: str) -> dict[str, dict]:
    """Paragraph id -> {text, source, filed, url}, for checking the model's quotes."""
    path = OUT.parent / "mdna" / f"{ticker}.json"
    docs = json.loads(path.read_text()) if path.exists() else []
    return {f"D{i}.P{j}": {"text": p, "source": d["source"], "filed": d["filed"], "url": d["url"]}
            for i, d in enumerate(docs, 1) for j, p in enumerate(d["paragraphs"], 1)}


if __name__ == "__main__":  # pragma: no cover
    build()
