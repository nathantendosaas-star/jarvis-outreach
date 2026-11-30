from pathlib import Path

from engine.gates import apply_research_gates
from engine.render_md import render_leads


def evidence():
    return {
        "L001": {"name": "Example Clinic", "phone": "+256701234567", "website": "https://example.test", "social": "", "source": "OSM", "osm_last_edit": "2026-01-01", "ps_mobile": "80", "cta": "true", "viewport": "true", "keyword_flags": "usd"},
        "L002": {"name": "No Contact", "phone": "", "website": "", "social": "", "source": "OSM"},
    }


def test_qualified_with_too_few_signals_is_downgraded_and_unknown_signal_dropped():
    summary = apply_research_gates([{"id": "L001", "tier": "mid", "verdict": "Qualified", "signals": [{"key": "ps_mobile", "type": "Digital"}, {"key": "invented", "type": "Digital"}]}], evidence(), currency="UGX")
    assert summary.results[0]["verdict"] == "Unverified"
    assert summary.results[0]["signals"] == [{"key": "ps_mobile", "type": "Digital"}]
    assert summary.invalid_signals == 1


def test_usd_qualified_requires_usd_pathway_and_no_contact_is_rejected():
    result = apply_research_gates([
        {"id": "L001", "verdict": "Qualified", "signals": [{"key": "ps_mobile"}, {"key": "cta"}, {"key": "viewport"}]},
        {"id": "L002", "verdict": "Unverified", "signals": []},
    ], evidence(), currency="USD").results
    assert result[0]["verdict"] == "Unverified"
    assert result[1]["verdict"] == "Rejected"


def test_renderer_includes_source_and_osm_edit_date():
    text = render_leads([{"id": "L001", "verdict": "Unverified", "tier": "mid", "signals": [], "reason": "check"}], evidence())
    assert "Source: OSM" in text
    assert "OSM last edited: 2026-01-01" in text
