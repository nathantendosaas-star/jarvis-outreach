from engine.drafts import banned_phrases, contact_links, validate_drafts, variety_offenders


def test_contact_links_encode_message_and_phone_digits():
    wa, mailto = contact_links("+256 701 234 567", "owner@example.test", "Hello there")
    assert wa.startswith("https://wa.me/256701234567?text=")
    assert "Hello%20there" in wa
    assert mailto.startswith("mailto:owner@example.test?body=")


def test_banned_phrase_and_repeated_opening_are_detected():
    assert "we offer" in banned_phrases("We offer a quick review")
    items = [{"lead_id": "L1", "m1": "Hello there. I noticed your site."}, {"lead_id": "L2", "m1": "Hello there. I noticed another site."}]
    assert set(variety_offenders(items)) == {"L1", "L2"}


def test_unsupported_digit_is_rejected():
    assert validate_drafts([{"lead_id": "L1", "m1": "I noticed 9 seconds."}], {"pain": "8 seconds"}) == ["L1"]

