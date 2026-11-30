"""The out-of-sample test the brief asks for: Wirecard AG, FY2014-FY2018, screened as of its FY2018 annual report.

Wirecard reported under IFRS with expenses by nature, so the US GAAP inputs map as follows (config/wirecard.yaml has
every figure with its report and page):
- cost of goods sold = cost of materials; SG&A = personnel + other operating expenses;
- receivables and payables include the 'acquiring business' lines, which hold the third-party-partner balances at the
  centre of the fraud (shown separately from FY2015; FY2013 already includes them);
- long-term debt = non-current interest-bearing liabilities; no lease right-of-use assets before IFRS 16 (2019);
- operating cash flow as first reported (the FY2016 report widened the definition and restated FY2015).
"""
from __future__ import annotations

import json

import pandas as pd
import yaml

from fsad import inputs, ratios
from fsad.sec import ROOT

TICKER = "WDI"


def config() -> dict:
    return yaml.safe_load((ROOT / "config" / "wirecard.yaml").read_text())


def panel(cfg: dict) -> pd.DataFrame:
    rows = []
    for y, d in sorted(cfg["years"].items()):
        rec = d["trade_and_other_receivables"] + d.get("acquiring_receivables", 0)
        pay = d["trade_payables"] + d.get("acquiring_liabilities", 0)
        rows.append({
            "ticker": TICKER, "fy_end": f"{y}-12-31", "filed": f"{y + 1}-04", "revenue": d["revenue"],
            "cogs": d["cost_of_materials"], "receivables": rec, "inventory": d["inventories"],
            "current_assets": d["current_assets_total"], "ppe": d["property_plant_equipment"], "rou_assets": 0.0,
            "assets": d["total_assets"], "current_liabilities": d["current_liabilities_total"],
            "lt_debt": d["interest_bearing_liabilities"],
            "liabilities": d["current_liabilities_total"] + d["non_current_liabilities_total"],
            "liabilities_and_equity": d["total_assets"], "equity": d["total_equity"],
            "depreciation": d["depreciation_amortization"],
            "sga": d["personnel_expenses"] + d["other_operating_expenses"],
            "selling_marketing": None, "general_admin": None, "net_income": d["net_income"],
            "cfo": d["cash_flow_operating"], "payables": pay, "retained_earnings": d["retained_earnings"],
            "ebit": d["ebit"], "pretax": None, "interest_expense": None, "income_tax": None,
            "shares": d["shares_outstanding"], "price": d["share_price_year_end_eur"],
        })
    return pd.DataFrame(rows)


def ratio_table(cfg: dict) -> pd.DataFrame:
    p = panel(cfg)
    px = pd.Series(p["price"].to_numpy(), index=pd.to_datetime(p["fy_end"]))
    r = ratios.company_ratios(p.drop(columns="price"), px)
    r.insert(0, "ticker", TICKER)
    return r


def docs(cfg: dict) -> list[dict]:
    """Management commentary: the short verbatim quotes taken from the annual reports, grouped by report."""
    out = {}
    for q in cfg["management_quotes"]:
        d = out.setdefault(q["year"], {"source": f"Wirecard Annual Report {q['year']} (combined management report)",
                                        "filed": f"{q['year'] + 1}-04", "url": q["url"], "kind": "annual_report",
                                        "paragraphs": []})
        d["paragraphs"].append(f"(p. {q['page']}) \"{q['quote']}\"")
    return [out[y] for y in sorted(out)]


def history(cfg: dict) -> list[str]:
    return ["The FY2018 annual report restated FY2017 under IAS 8 (revenue 1,489.954m to 1,488.6m; net income "
            "259.7m to 256.1m; total assets 4,527.5m to 4,532.8m).",
            "The FY2016 annual report widened the operating cash flow definition to include banking operations and "
            "restated FY2015 operating cash flow from 178.3m to 357.9m. Management also reports an 'adjusted' "
            "operating cash flow that excludes acquiring-business receivables and liabilities, which it calls "
            "transitory.",
            "Receivables of the acquiring business (balances with credit card organisations, banks and acquiring "
            "partners): EUR 283.9m (2014), 334.1m (2015), 402.4m (2016), 442.0m (2017), 684.9m (2018); included in "
            "receivables and DSO above.",
            "Management's adjusted operating cash flow (excluding acquiring-business items): EUR " + ", ".join(
                f"{cfg['years'][y]['cash_flow_operating_adjusted'] / 1e6:,.1f}m ({y})" for y in range(2014, 2019))
            + "."]


def build() -> str:
    cfg = config()
    r = ratio_table(cfg).tail(5).reset_index(drop=True)
    r.to_csv(ROOT / "data" / "wirecard_ratios.csv", index=False)
    d = docs(cfg)
    (ROOT / "data" / "mdna" / f"{TICKER}.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))
    note = ("Currency: EUR (the 'Revenue ($M)' rows are EUR millions). IFRS reporter; mappings in the project "
            "methodology. Management commentary is limited to short verbatim excerpts from the annual reports "
            "(no earnings releases or transcripts were collected).\n\n")
    text = inputs.render(cfg["company"], TICKER, cfg["screen_date"], inputs.panel_table(r), history(cfg), d, note,
                         "Five-year quantitative ratio panel (annual reports, as first reported)",
                         "Management commentary: short verbatim excerpts from the annual reports")
    (inputs.OUT / f"{TICKER}.md").write_text(text)
    return text


if __name__ == "__main__":  # pragma: no cover
    print(build())
