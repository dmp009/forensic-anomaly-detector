"""The annual panel the screen reads: XBRL values as first reported, and as known on the screen date.

For each company, the fiscal years are the period ends of the last six original 10-Ks filed on or before the screen
date (six so the first of the five ratio years has a prior year). A value is taken from the earliest 10-K or 10-K/A
that reported it ("first reported") and, separately, from the latest one filed by the screen date ("as known"); a
gap between the two is a restatement or reclassification that was public on the screen date.
"""
from __future__ import annotations

import pandas as pd

from fsad.sec import ROOT, Edgar, universe

# concept: XBRL tags in order of preference (the first tag with a value for that year wins)
CONCEPTS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold",
             "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization"],
    "receivables": ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent",
                    "AccountsNotesAndLoansReceivableNetCurrent",
                    "AccountsReceivableNet", "AccountsReceivableGrossCurrent"],
    "inventory": ["InventoryNet", "InventoryFinishedGoodsNetOfReserves", "InventoryGross",
                  "RetailRelatedInventoryMerchandise"],
    "current_assets": ["AssetsCurrent"],
    "ppe": ["PropertyPlantAndEquipmentNet",
            "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization",
            "PropertyPlantAndEquipmentNetExcludingCapitalLeasedAssets"],
    "assets": ["Assets"],
    "rou_assets": ["OperatingLeaseRightOfUseAsset"],
    "current_liabilities": ["LiabilitiesCurrent"],
    "lt_debt": ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations",
                "LongTermDebtAndFinanceLeasesNoncurrent", "LongTermNotesPayable", "ConvertibleNotesPayableNoncurrent",
                "SeniorLongTermNotes", "ConvertibleLongTermNotesPayable"],
    "liabilities": ["Liabilities"],
    "liabilities_and_equity": ["LiabilitiesAndStockholdersEquity"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "depreciation": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization",
                     "DepreciationAmortizationAndAccretionNet", "Depreciation"],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "selling_marketing": ["SellingAndMarketingExpense"],
    "general_admin": ["GeneralAndAdministrativeExpense"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "payables": ["AccountsPayableCurrent", "AccountsPayableTradeCurrent",
                 "AccountsPayableAndAccruedLiabilitiesCurrent"],
    "retained_earnings": ["RetainedEarningsAccumulatedDeficit"],
    "ebit": ["OperatingIncomeLoss"],
    "pretax": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "income_tax": ["IncomeTaxExpenseBenefit"],
    "interest_expense": ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"],
}
FLOWS = {"revenue", "cogs", "depreciation", "sga", "selling_marketing", "general_admin", "net_income", "cfo", "ebit",
         "pretax", "interest_expense", "income_tax"}
ANNUAL = (350, 380)  # days in a fiscal year, 52/53-week years included


def _entries(facts: dict, tag: str, unit: str = "USD", ns: str = "us-gaap") -> pd.DataFrame:
    rows = facts["facts"].get(ns, {}).get(tag, {}).get("units", {}).get(unit, [])
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df[df["form"].isin(["10-K", "10-K/A"])].copy()
    df["end"] = pd.to_datetime(df["end"])
    df["filed"] = pd.to_datetime(df["filed"])
    if "start" in df:
        df["days"] = (df["end"] - pd.to_datetime(df["start"])).dt.days
    return df


def fiscal_years(facts: dict, screen: pd.Timestamp, n: int) -> pd.DataFrame:
    """The last n fiscal-year ends with an annual net income in a 10-K filed by the screen date, each with the
    accession and date of the first 10-K that reported it. Built from annual periods, not from one balance sheet per
    filing, because a late filer can cover two years in one 10-K (Super Micro's FY2018-2019, filed December 2019)."""
    ni = pd.concat([_entries(facts, t) for t in ("NetIncomeLoss", "ProfitLoss")])  # Caterpillar stopped using the first
    ni = ni[(ni["form"] == "10-K") & (ni["filed"] <= screen) & ni["days"].between(*ANNUAL)]
    per = ni.sort_values("filed").drop_duplicates("end", keep="first")[["accn", "end", "filed"]]
    return per.sort_values("end").tail(n).reset_index(drop=True)


def _pick(df: pd.DataFrame, end: pd.Timestamp, flow: bool, screen: pd.Timestamp) -> tuple[float, float] | None:
    m = df[(df["end"] == end) & (df["filed"] <= screen)]
    if flow:
        m = m[m["days"].between(*ANNUAL)] if "days" in m else m.iloc[0:0]
    elif "days" in m:
        m = m[m["days"].isna()]
    if m.empty:
        return None
    m = m.sort_values("filed")
    return float(m["val"].iloc[0]), float(m["val"].iloc[-1])


def company_panel(facts: dict, screen: pd.Timestamp, n: int) -> pd.DataFrame:
    fys = fiscal_years(facts, screen, n)
    cache = {}
    rows = []
    for _, fy in fys.iterrows():
        row = {"fy_end": fy["end"].date(), "filed": fy["filed"].date(), "accn": fy["accn"]}
        for concept, tags in CONCEPTS.items():
            for tag in tags:
                if tag not in cache:
                    cache[tag] = _entries(facts, tag)
                got = None if cache[tag].empty else _pick(cache[tag], fy["end"], concept in FLOWS, screen)
                if got:
                    row[concept], row[f"{concept}__latest"] = got
                    row[f"{concept}__tag"] = tag
                    break
        sh = _entries(facts, "EntityCommonStockSharesOutstanding", "shares", "dei")
        row["shares"] = float(sh.loc[sh["accn"] == fy["accn"], "val"].sum()) if not sh.empty else 0.0
        if not row["shares"]:
            # shortcut: multi-class issuers tag cover-page shares by class, which companyfacts omits; the diluted
            # weighted average for the year stands in (it understates Up-C issuers such as Carvana's Class B)
            wa = _entries(facts, "WeightedAverageNumberOfDilutedSharesOutstanding", "shares")
            got = None if wa.empty else _pick(wa, fy["end"], True, screen)
            row["shares"] = got[0] if got else None
        rows.append(row)
    return pd.DataFrame(rows)


def build(client: Edgar | None = None) -> pd.DataFrame:
    u = universe()
    client = client or Edgar()
    screen = pd.Timestamp(u["screen_date"])
    out = []
    for ticker, (_name, cik, _etf, _group) in u["companies"].items():
        p = company_panel(client.facts(cik), screen, u["fiscal_years"] + 1)
        p.insert(0, "ticker", ticker)
        p["amendments_by_screen"] = sum(pd.Timestamp(a["filed"]) <= screen for a in amendment_list(client, cik))
        out.append(p)
    panel = pd.concat(out, ignore_index=True)
    panel.to_csv(ROOT / "data" / "panel.csv", index=False)
    return panel


def amendment_list(client: Edgar, cik: str) -> list[dict]:
    """10-K/A filings by accession, from the XBRL facts (covers more history than the submissions 'recent' list)."""
    seen = {}
    for ns in client.facts(cik)["facts"].values():
        for tag in ns.values():
            for unit in tag["units"].values():
                for e in unit:
                    if e.get("form") == "10-K/A":
                        seen[e["accn"]] = e["filed"]
    return [{"accn": a, "filed": f} for a, f in sorted(seen.items(), key=lambda x: x[1])]


if __name__ == "__main__":  # pragma: no cover - network
    p = build()
    core = [c for c in CONCEPTS if not c.endswith("__tag")]
    print(p.groupby("ticker").size().to_string())
    print("missing values by concept:")
    print(p[[c for c in core if c in p]].isna().sum().to_string())
