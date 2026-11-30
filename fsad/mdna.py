"""Management commentary for the model: MD&A (10-K Item 7) and the year-end earnings release (8-K, Item 2.02).

Earnings-call transcripts are not freely licensed, so the earnings release, which management writes and files for the
same quarter, stands in for them. For each company the window is the last three 10-Ks filed by the screen date. The
text is cut to paragraphs that speak to the ratio panel (revenue, margins, receivables, inventory, cash flow,
reserves, customers, related parties), each kept with its source, filing date and URL so a quote can be checked.
"""
from __future__ import annotations

import json
import re
import warnings
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

from fsad.sec import ROOT, Edgar, universe

OUT = ROOT / "data" / "mdna"
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
KEYWORDS = re.compile(
    r"revenue|\bsales\b|margin|outlook|guidance|gross (margin|profit)|receivable|inventor|cash (flow|provided)|"
    r"working capital|days sales|"
    r"reserve|allowance|accru|channel|distributor|backlog|demand|customer|related part|warrant|impairment|"
    r"write-?down|restat|material weakness|internal control|bill-and-hold|rebate|returns|shipping|freight",
    re.I)
MAX_PARAS = {"mdna": 28, "release": 12}
MAX_WORDS = 160


def all_filings(client: Edgar, cik: str) -> pd.DataFrame:
    """Every filing in the submissions index, the 'recent' block plus the older pages."""
    sub = client.submissions(cik)
    blocks = [sub["filings"]["recent"]]
    for f in sub["filings"].get("files", []):
        blocks.append(client.json(f"https://data.sec.gov/submissions/{f['name']}", Path(client_cache(f["name"]))))
    cols = ["accessionNumber", "filingDate", "reportDate", "form", "primaryDocument", "items"]
    return pd.concat([pd.DataFrame({c: b[c] for c in cols}) for b in blocks], ignore_index=True)


def client_cache(name: str) -> Path:
    return ROOT / "data" / "raw" / "subs" / name


def html_text(raw: bytes) -> str:
    soup = BeautifulSoup(raw, "lxml")
    for t in soup(["script", "style"]):
        t.decompose()
    for t in soup.find_all(["p", "div", "tr", "br", "li", "h1", "h2", "h3", "h4"]):
        t.append("\n")
    text = soup.get_text(" ")
    text = re.sub(r"[ \xa0\t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text)


DASH = "[.:\\-\u2013\u2014]?"  # hyphen, en dash, em dash
ITEM7 = re.compile(r"item\s*7\s*" + DASH + r"\s*management\S*\s+discussion", re.I)
END7 = re.compile(r"item\s*7a\s*" + DASH + r"\s*quantitative|item\s*8\s*" + DASH + r"\s*financial statements", re.I)


def item7(text: str) -> str:
    """The longest span from an Item 7 heading to the next Item 7A/8 heading (skips the table of contents)."""
    best = ""
    for m in ITEM7.finditer(text):
        e = END7.search(text, m.end())
        span = text[m.start(): e.start() if e else len(text)]
        if len(span) > len(best):
            best = span
    return best


def paragraphs(text: str, min_words: int = 25) -> list[str]:
    out = []
    for p in re.split(r"\n\s*\n", text):
        p = " ".join(p.split())
        words = p.split()
        if len(words) < min_words or not KEYWORDS.search(p) or sum(c.isdigit() for c in p) > len(p) * 0.25:
            continue  # short headings, tables and paragraphs off topic
        out.append(" ".join(words[:MAX_WORDS]) + (" …" if len(words) > MAX_WORDS else ""))
    return out


def ranked(paras: list[str], k: int) -> list[str]:
    """The k paragraphs with the most keyword hits, kept in document order."""
    keep = sorted(sorted(range(len(paras)), key=lambda i: -len(KEYWORDS.findall(paras[i])))[:k])
    return [paras[i] for i in keep]


def doc_url(cik: str, accession: str, name: str) -> str:
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/{name}"


def exhibit(client: Edgar, cik: str, accession: str, pattern: str, primary: str | None = None) -> str | None:
    """An exhibit's file name by pattern; with `primary` given, any other HTML document is the fallback (issuers name
    exhibits freely: 'a9918-k123123.htm' is Carvana's Exhibit 99.1)."""
    acc = accession.replace("-", "")
    idx = client.json(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/index.json",
                      ROOT / "data" / "raw" / "docs" / f"{cik}_{acc}_index.json")
    htm = [i["name"] for i in idx["directory"]["item"] if i["name"].lower().endswith((".htm", ".html"))
           and not re.fullmatch(r"R\d+\.htm", i["name"]) and "index" not in i["name"]
           and i["name"] != primary]
    names = [n for n in htm if re.search(pattern, n, re.I)] or (htm if primary else [])
    return sorted(names)[0] if names else None


def company(client: Edgar, ticker: str, cik: str, screen: pd.Timestamp, n_10k: int = 3) -> list[dict]:
    f = all_filings(client, cik)
    f["filingDate"] = pd.to_datetime(f["filingDate"])
    tenks = f[(f["form"] == "10-K") & (f["filingDate"] <= screen)].sort_values("filingDate").tail(n_10k)
    docs = []
    for _, k in tenks.iterrows():
        text = item7(html_text(client.document(cik, k["accessionNumber"], k["primaryDocument"])))
        name = k["primaryDocument"]
        if len(text) < 5000:  # MD&A incorporated by reference to the annual report exhibit
            ex13 = exhibit(client, cik, k["accessionNumber"], r"ex-?13")
            if ex13:
                name = ex13
                text = html_text(client.document(cik, k["accessionNumber"], ex13))
        docs.append({"source": f"10-K MD&A, fiscal year ended {k['reportDate']}",
                     "filed": k["filingDate"].date().isoformat(),
                     "url": doc_url(cik, k["accessionNumber"], name), "kind": "mdna",
                     "paragraphs": ranked(paragraphs(text), MAX_PARAS["mdna"])})
    # year-end earnings releases: 8-Ks with Item 2.02 from the fiscal year end to ten days after the latest 10-K
    last = tenks.iloc[-1]
    window = (pd.Timestamp(last["reportDate"]), min(last["filingDate"] + pd.Timedelta(days=10), screen))
    er = f[(f["form"] == "8-K") & f["items"].fillna("").str.contains("2.02", regex=False)
           & f["filingDate"].between(*window)]
    for _, e in er.sort_values("filingDate").head(2).iterrows():  # a preliminary 8-K, then the full release
        ex = exhibit(client, cik, e["accessionNumber"], r"ex-?99[-_.]?1|ex991|exhibit99|99-?1|earnings|release",
                     e["primaryDocument"])
        if ex:
            text = html_text(client.document(cik, e["accessionNumber"], ex))
            docs.append({"source": f"Earnings release (8-K Item 2.02), period ended {last['reportDate']}",
                         "filed": e["filingDate"].date().isoformat(), "url": doc_url(cik, e["accessionNumber"], ex),
                         "kind": "release", "paragraphs": ranked(paragraphs(text, 15), MAX_PARAS["release"])})
    return docs


def build() -> None:
    u = universe()
    client = Edgar()
    OUT.mkdir(parents=True, exist_ok=True)
    for ticker, (_name, cik, _etf, _group) in u["companies"].items():
        docs = company(client, ticker, cik, pd.Timestamp(u["screen_date"]))
        (OUT / f"{ticker}.json").write_text(json.dumps(docs, indent=1, ensure_ascii=False))
        print(ticker, [(d["kind"], d["filed"], len(d["paragraphs"]),
                        sum(len(p.split()) for p in d["paragraphs"])) for d in docs])


def load(ticker: str) -> list[dict]:
    return json.loads((OUT / f"{ticker}.json").read_text())


if __name__ == "__main__":  # pragma: no cover - network
    build()
