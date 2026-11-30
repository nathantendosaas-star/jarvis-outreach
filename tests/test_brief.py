from engine.brief import Brief, BriefValidationError


def test_brief_sanitizes_control_characters_and_delimits_prompt_data():
    brief = Brief.from_mapping({"run_id": "r1", "offer": "Web\nsite", "niche": "clinic", "area": "Kampala", "price": "250", "currency": "usd", "leads_wanted": "3"})
    assert brief.offer == "Website"
    assert "<BRIEF_DATA>" in brief.prompt_data()
    assert "currency=USD" in brief.prompt_data()


def test_brief_rejects_invalid_price_and_currency():
    base = {"run_id": "r1", "offer": "Website", "niche": "clinic", "area": "Kampala", "price": "0", "currency": "USD"}
    try:
        Brief.from_mapping(base)
    except BriefValidationError as error:
        assert "positive" in str(error)
    else:
        raise AssertionError("expected validation error")
