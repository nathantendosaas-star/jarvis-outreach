from engine.pain_evidence import build_pain_packs, validate_pain_results


def rows():
    leads = [
        {"lead_id": "L1", "name": "Alpha Clinic", "website": "https://alpha.test"},
        {"lead_id": "L2", "name": "Beta Clinic", "website": "https://beta.test", "distance_m": "20"},
        {"lead_id": "L3", "name": "Gamma Clinic", "website": "https://gamma.test", "distance_m": "40"},
    ]
    evidence = {
        "L1": {"status_code": "200", "ps_mobile": "31", "lcp": "9.2", "cta": "false", "wa_link": "false", "booking": "false", "ssl_ok": "true"},
        "L2": {"status_code": "200", "ps_mobile": "78", "lcp": "3.1", "cta": "true", "wa_link": "true", "booking": "true"},
        "L3": {"status_code": "200", "ps_mobile": "70", "lcp": "3.4", "cta": "true", "wa_link": "true", "booking": "false"},
    }
    return leads, evidence


def test_pack_contains_competitors_and_no_review_text_when_unavailable():
    leads, evidence = rows()
    pack = build_pain_packs(leads, evidence)[0]
    assert "E: " in pack.text
    assert "C1: Beta Clinic" in pack.text
    assert "C2: Gamma Clinic" in pack.text
    assert "R1:" not in pack.text
    assert "E:lcp" in pack.evidence_ids


def test_validation_drops_unknown_citations_and_duplicate_themes():
    leads, evidence = rows()
    pack = build_pain_packs(leads, evidence)[0]
    result = validate_pain_results([{
        "lead_id": "L1",
        "pain_points": [
            {"theme": "speed", "evidence": ["E:lcp"]},
            {"theme": "speed", "evidence": ["E:ps_mobile"]},
        ],
    }], [pack])[0]
    assert len(result["pain_points"]) == 1
    assert result["thin_evidence"] is True

