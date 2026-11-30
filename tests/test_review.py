from engine.review import route_reviews


def lead(**extra):
    base = {"name": "Kampala Care", "area": "Kampala", "phone": "0701234567", "website": "https://care.test", "source": "OSM", "osm_last_edit": "2026-01-01", "status_code": "200", "social_link_present": "true", "wa_link": "true"}
    base.update(extra)
    return base


def test_approved_routes_to_crm_and_only_verified_whatsapp_is_written():
    routed = route_reviews([{"id": "L001", "verdict": "Approved", "tier": "mid-market", "decision_maker": "Owner", "outreach_angle": "whatsapp", "evidence_summary": ["live site"]}], {"L001": lead()}, [], niche="clinics", price="250", currency="USD", reviewed_on="2026-02-01")
    assert len(routed.crm) == 1
    assert routed.crm[0][0] == "Kampala Care"
    assert routed.crm[0][8] == "+256701234567"


def test_duplicate_is_rejected_before_model_approval():
    routed = route_reviews([{"id": "L001", "verdict": "Approved"}], {"L001": lead()}, [{"Name": "Kampala Care", "Phone": "+256701234567"}], niche="clinics", price="250", currency="UGX")
    assert not routed.crm
    assert routed.rejected[0][2] == "Duplicate"


def test_weak_existence_is_held_for_manual_followup():
    routed = route_reviews([{"id": "L001", "verdict": "Approved"}], {"L001": lead(status_code="", website="", social_link_present="false")}, [], niche="clinics", price="250", currency="UGX")
    assert routed.holding[0][0] == "L001"
    assert "existence signals" in routed.holding[0][2].casefold()
