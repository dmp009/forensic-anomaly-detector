import numpy as np
import pandas as pd
import pytest

from fsad import panel, ratios

PREV = dict(revenue=100, cogs=60, receivables=10, current_assets=50, ppe=30, rou_assets=0, assets=100,
            current_liabilities=20, lt_debt=20, depreciation=5, sga=10, net_income=5, cfo=5)
CUR = dict(revenue=120, cogs=72, receivables=18, current_assets=60, ppe=36, rou_assets=0, assets=120,
           current_liabilities=24, lt_debt=24, depreciation=6, sga=12, net_income=10, cfo=4)


def test_beneish_hand_example():
    # Only receivables (DSRI 1.5), growth (SGI 1.2) and accruals (TATA 0.05) move; the other indices are 1.
    idx, imputed = ratios.beneish(pd.Series(CUR, dtype=float), pd.Series(PREV, dtype=float))
    assert idx["dsri"] == pytest.approx(1.5)
    assert idx["sgi"] == pytest.approx(1.2)
    assert idx["tata"] == pytest.approx(0.05)
    for k in ("gmi", "aqi", "depi", "sgai", "lvgi"):
        assert idx[k] == pytest.approx(1.0)
    assert imputed == []
    assert ratios.m_score(idx) == pytest.approx(-1.60765, abs=1e-5)
    assert ratios.m_score(idx) > ratios.M_THRESHOLD


def test_negative_revenue_makes_revenue_indices_neutral():
    cur = pd.Series({**CUR, "revenue": -10}, dtype=float)
    idx, imputed = ratios.beneish(cur, pd.Series(PREV, dtype=float))
    assert set(imputed) == {"dsri", "gmi", "sgi", "sgai"}
    assert all(idx[k] == 1.0 for k in imputed)


def test_lease_assets_count_as_hard_assets():
    # Adopting ASC 842 adds a right-of-use asset; AQI must not read it as a jump in soft assets.
    cur = pd.Series({**CUR, "assets": 150, "rou_assets": 24}, dtype=float)
    idx, _ = ratios.beneish(cur, pd.Series(PREV, dtype=float))
    assert idx["aqi"] == pytest.approx(1.0)


def test_altman_zones():
    assert ratios.z_zone(1.5) == "distress"
    assert ratios.z_zone(2.5) == "grey"
    assert ratios.z_zone(3.5) == "safe"
    assert ratios.z_zone(np.nan) == "n/a"


def test_revisions_report_only_material_changes():
    r = pd.Series({"revenue": 100.0, "revenue__latest": 100.2, "assets": 100.0, "assets__latest": 90.0})
    assert ratios.revisions(r) == {"assets": -0.1}


def _facts(entries):
    return {"facts": {"us-gaap": {tag: {"units": {"USD": rows}} for tag, rows in entries.items()}}}


def _e(end, val, filed, accn, form="10-K", start=None):
    d = {"end": end, "val": val, "filed": filed, "accn": accn, "form": form}
    if start:
        d["start"] = start
    return d


def test_first_reported_vs_latest_and_two_years_in_one_filing():
    # FY2018 and FY2019 first appear together in a late 10-K; FY2019 is later restated, after the screen date too.
    ni = [_e("2018-06-30", 10, "2019-12-19", "a1", start="2017-07-01"),
          _e("2019-06-30", 20, "2019-12-19", "a1", start="2018-07-01"),
          _e("2019-06-30", 18, "2020-08-31", "a2", start="2018-07-01"),
          _e("2020-06-30", 30, "2020-08-31", "a2", start="2019-07-01"),
          _e("2019-06-30", 15, "2021-08-31", "a3", start="2018-07-01")]
    facts = _facts({"NetIncomeLoss": ni})
    fys = panel.fiscal_years(facts, pd.Timestamp("2020-12-31"), 6)
    assert [d.date().isoformat() for d in fys["end"]] == ["2018-06-30", "2019-06-30", "2020-06-30"]
    assert fys["filed"].iloc[1] == pd.Timestamp("2019-12-19")
    got = panel._pick(panel._entries(facts, "NetIncomeLoss"), pd.Timestamp("2019-06-30"), True,
                      pd.Timestamp("2020-12-31"))
    assert got == (20.0, 18.0)  # first reported, and as known on the screen date (not the 2021 figure)
