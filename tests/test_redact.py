from engine.redact import redact, safe_event


def test_redacts_contact_data_and_urls():
    result = redact("Call +256 701234567 or owner@example.com at https://example.com/a")
    assert "+256" not in result
    assert "@example" not in result
    assert "https://" not in result


def test_safe_event_only_keeps_metrics():
    assert safe_event("Audit", count=3, business_name="private") == {"stage": "Audit", "count": 3}
