from fsad.validate import check

PARAS = {"D1.P2": {"text": "Collections remained strong, and we believe our receivables are of high quality.",
                   "source": "10-K MD&A", "filed": "2024-02-20", "url": "u"}}


def _result(quote="collections remained strong", ref="D1.P2", date="2024-02-20", pattern="none_yet", sev=4):
    return {"gaps": [{"gap_id": "G1", "metric_trend": "DSO up 40%",
                      "contradictory_management_claim": {"quote": quote, "context": "c", "source": "s", "date": date,
                                                         "ref": ref},
                      "severity_score": sev, "fraud_pattern_match": pattern, "recommended_diligence_step": "d"}],
            "composite_risk_score": 5, "recommendation": "pass", "short_thesis_or_pass": "p"}


def test_valid_answer_passes():
    assert check(_result(), PARAS) == []


def test_quote_must_be_verbatim_and_short():
    assert "quote not found" in check(_result(quote="collections were strong"), PARAS)[0]
    long = "Collections remained strong, and we believe our receivables are of high quality. " * 2
    assert any("15 or more words" in e for e in check(_result(quote=long), PARAS))


def test_enums_ranges_refs_and_dates():
    errs = check(_result(pattern="fraud", sev=11, ref="D9.P1"), PARAS)
    assert any("unknown pattern" in e for e in errs)
    assert any("severity" in e for e in errs)
    assert any("unknown ref" in e for e in errs)
    assert "filed 2024-02-20" in check(_result(date="2024-01-01"), PARAS)[0]


def test_empty_gap_list_is_valid():
    r = _result()
    r["gaps"] = []
    assert check(r, PARAS) == []
