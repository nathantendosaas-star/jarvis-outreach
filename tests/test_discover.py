import json
from datetime import UTC, datetime
from pathlib import Path

from engine.discover import KAMPALA_BBOX, OSMDiscovery, build_overpass_query, filter_elements, normalize_phone, resolve_niche


FIXTURE = Path(__file__).parent / "fixtures" / "overpass_clinics.json"


def test_known_niche_builds_bounded_overpass_query():
    niche = resolve_niche("hospitals and clinics")
    query = build_overpass_query(niche, KAMPALA_BBOX)
    assert niche.low_tag_confidence is False
    assert '[out:json][timeout:60]' in query
    assert 'out center tags;' in query
    assert 'amenity"="clinic' in query


def test_unknown_niche_uses_safe_name_regex():
    niche = resolve_niche("roofing companies")
    assert niche.low_tag_confidence is True
    assert niche.queries[0]["key"] == "name"
    assert "roofing" in niche.queries[0]["regex"]


def test_legal_niche_matches_specific_terms_without_matching_generic_company():
    legal = resolve_niche("law firms in Kampala")
    assert legal.name == "law offices"
    assert legal.low_tag_confidence is False

    unrelated = resolve_niche("roofing companies")
    assert unrelated.name == "roofing companies"
    assert unrelated.low_tag_confidence is True
    assert unrelated.queries[0]["key"] == "name"


def test_niche_alias_matching_uses_word_boundaries():
    legal = resolve_niche("legal advocates")
    assert legal.name == "law offices"
    unrelated = resolve_niche("flooring contractors")
    assert unrelated.low_tag_confidence is True


def test_phone_normalization_marks_only_mobile_as_wa_possible():
    phone, kind, wa_possible = normalize_phone("0701234567")
    assert phone == "+256701234567"
    assert kind == "mobile"
    assert wa_possible is True


def test_candidate_sheet_row_does_not_include_wa_capability_flag():
    candidate = filter_elements(json.loads(FIXTURE.read_text())["elements"])[0]
    assert len(candidate.sheet_row("run-1")) == 10


def test_filters_closed_and_duplicate_candidates_and_lowers_stale_priority():
    elements = json.loads(FIXTURE.read_text())["elements"]
    candidates = filter_elements(elements, now=datetime(2026, 1, 1, tzinfo=UTC))
    assert [candidate.name for candidate in candidates] == ["Kampala Care Clinic", "Old Dental Centre"]
    assert candidates[0].lead_id == "L001"
    assert candidates[1].priority < candidates[0].priority


def test_requires_contact_email_for_identifying_user_agent():
    try:
        OSMDiscovery(user_agent="invalid", overpass_urls=["https://example.test"], nominatim_url="https://example.test")
    except ValueError as error:
        assert "BOT_CONTACT" in str(error)
    else:
        raise AssertionError("expected contact validation")
