"""SEC EDGAR access: XBRL company facts, the filing index and the 10-K documents.

The SEC asks for a contact in the User-Agent: set SEC_CONTACT in the environment or in a git-ignored .env file.
Raw downloads go to data/raw/ (git-ignored); only the derived panel and short MD&A excerpts are committed.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
UA_DEFAULT = "forensic-anomaly-detector research"


def universe() -> dict:
    return yaml.safe_load((ROOT / "config" / "universe.yaml").read_text())


def _contact() -> str:
    if c := os.environ.get("SEC_CONTACT"):
        return c
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() == "SEC_CONTACT" and v.strip():
                return v.strip().strip("'\"")
    raise RuntimeError("Set SEC_CONTACT (env or .env): the SEC requires a contact in the User-Agent")


class Edgar:
    """A polite client: at most ~8 requests a second, retries on 429/5xx, files cached under data/raw/."""

    def __init__(self) -> None:
        self.s = requests.Session()
        self.s.headers["User-Agent"] = f"{UA_DEFAULT} {_contact()}"
        self._last = 0.0

    def get(self, url: str, cache: Path) -> bytes:
        if cache.exists():
            return cache.read_bytes()
        for attempt in range(4):
            time.sleep(max(0.0, self._last + 0.13 - time.monotonic()))
            self._last = time.monotonic()
            r = self.s.get(url, timeout=60)
            if r.status_code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_bytes(r.content)
            return r.content
        raise RuntimeError(url)

    def json(self, url: str, cache: Path) -> dict:
        return json.loads(self.get(url, cache))

    def facts(self, cik: str) -> dict:
        return self.json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", RAW / "facts" / f"{cik}.json")

    def submissions(self, cik: str) -> dict:
        return self.json(f"https://data.sec.gov/submissions/CIK{cik}.json", RAW / "subs" / f"{cik}.json")

    def document(self, cik: str, accession: str, name: str) -> bytes:
        acc = accession.replace("-", "")
        return self.get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/{name}",
                        RAW / "docs" / f"{cik}_{acc}_{name}")

    def tickers(self) -> dict:
        return self.json("https://www.sec.gov/files/company_tickers.json", RAW / "company_tickers.json")


def check_ciks(client: Edgar) -> list[str]:
    """Problems where config/universe.yaml disagrees with the SEC's own ticker list."""
    sec = {v["ticker"]: f"{int(v['cik_str']):010d}" for v in client.tickers().values()}
    return [f"{t}: config {c[1]} vs SEC {sec.get(t)}" for t, c in universe()["companies"].items()
            if sec.get(t) != c[1]]


def ten_ks(client: Edgar, cik: str) -> list[dict]:
    """Original 10-K filings (no amendments), newest first: accession, filing date, period, primary document."""
    rec = client.submissions(cik)["filings"]["recent"]
    rows = [{"accession": a, "filed": f, "period": p, "doc": d}
            for a, f, p, d, form in zip(rec["accessionNumber"], rec["filingDate"], rec["reportDate"],
                                        rec["primaryDocument"], rec["form"], strict=True) if form == "10-K"]
    return rows


def amendments(client: Edgar, cik: str) -> list[dict]:
    """10-K/A filings: part of the restatement history the prompt asks for."""
    rec = client.submissions(cik)["filings"]["recent"]
    return [{"filed": f, "period": p} for f, p, form in zip(rec["filingDate"], rec["reportDate"], rec["form"],
                                                             strict=True) if form == "10-K/A"]


if __name__ == "__main__":  # pragma: no cover - network
    print(check_ciks(Edgar()) or "all CIKs match the SEC ticker list")
