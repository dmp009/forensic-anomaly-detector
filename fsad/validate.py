"""Checks on the model's answer that code can make: the schema, the enums and ranges, and every quote is fewer than
15 words and appears verbatim in the paragraph it cites, with that paragraph's source and filing date."""
from __future__ import annotations

import json
import re
import unicodedata

from fsad.inputs import refs
from fsad.sec import ROOT, universe

PATTERNS = {"channel_stuffing", "premature_revenue_recognition", "capitalized_expenses", "related_party_transactions",
            "inventory_obsolescence_hiding", "receivables_quality_deterioration", "off_balance_sheet_concealment",
            "cookie_jar_reserves", "round_tripping", "none_yet"}
GAP_KEYS = {"gap_id", "metric_trend", "contradictory_management_claim", "severity_score", "fraud_pattern_match",
            "recommended_diligence_step"}


QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).translate(QUOTES)
    return " ".join(s.split()).strip(" .…").lower()


def check(result: dict, paragraphs: dict[str, dict]) -> list[str]:
    errs = []
    for k in ("gaps", "composite_risk_score", "recommendation", "short_thesis_or_pass"):
        if k not in result:
            errs.append(f"missing {k}")
    if errs:
        return errs
    if not 1 <= float(result["composite_risk_score"]) <= 10:
        errs.append("composite_risk_score outside 1-10")
    if result["recommendation"] not in ("short", "pass"):
        errs.append(f"recommendation {result['recommendation']!r}")
    for g in result["gaps"]:
        gid = g.get("gap_id", "?")
        if missing := GAP_KEYS - set(g):
            errs.append(f"{gid}: missing {sorted(missing)}")
            continue
        if not 1 <= float(g["severity_score"]) <= 10:
            errs.append(f"{gid}: severity outside 1-10")
        if g["fraud_pattern_match"] not in PATTERNS:
            errs.append(f"{gid}: unknown pattern {g['fraud_pattern_match']!r}")
        c = g["contradictory_management_claim"]
        quote, ref = c.get("quote", ""), c.get("ref", "")
        if len(re.findall(r"\S+", quote)) >= 15:
            errs.append(f"{gid}: quote has 15 or more words")
        p = paragraphs.get(ref)
        if p is None:
            errs.append(f"{gid}: unknown ref {ref!r}")
        elif norm(quote) not in norm(p["text"]):
            errs.append(f"{gid}: quote not found verbatim in {ref}")
        elif c.get("date") != p["filed"]:
            errs.append(f"{gid}: date {c.get('date')} but {ref} was filed {p['filed']}")
    return errs


def run() -> dict[str, list[str]]:
    report = {}
    for t in [*universe()["companies"], "WDI"]:
        path = ROOT / "outputs" / "analysis" / f"{t}.json"
        if path.exists():
            report[t] = check(json.loads(path.read_text()), refs(t))
    (ROOT / "outputs" / "validation.json").write_text(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":  # pragma: no cover
    for t, e in run().items():
        print(t, "PASS" if not e else e)
