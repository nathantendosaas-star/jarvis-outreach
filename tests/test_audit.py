import asyncio

import httpx

from engine.audit import audit_site, parse_html


def test_parse_html_extracts_compact_signals_without_raw_page_text():
    result = parse_html('''<html><head><title>Care</title><meta name="viewport" content="width=device-width"><meta name="generator" content="WordPress"></head><body><h1>Book an appointment</h1><a href="https://wa.me/256701234567">WhatsApp</a><a href="mailto:a@example.com">Email</a><p>© 2024 USD insurance</p></body></html>''')
    assert result["viewport"] is True
    assert result["cta"] is True and result["booking"] is True
    assert result["wa_link"] is True and result["mailto"] is True
    assert set(result["keyword_flags"]) == {"usd", "insurance"}
    assert "Book an appointment" in result["hero_text"]


def test_audit_site_captures_status_and_html_signals_offline():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, text='<html><head><meta name="viewport" content="width=device-width"></head><body>Contact us <a href="https://wa.me/256701234567">WhatsApp</a></body></html>', request=request)

    transport = httpx.MockTransport(handler)
    async def run():
        async with httpx.AsyncClient(transport=transport, follow_redirects=True) as client:
            return await audit_site("L001", "https://example.test", headers={"User-Agent": "test@example.com"}, client=client)
    evidence = asyncio.run(run())
    assert evidence.status_code == "200"
    assert evidence.domain_resolves is True
    assert evidence.viewport is True and evidence.wa_link is True


def test_audit_site_records_no_website_without_network():
    evidence = asyncio.run(audit_site("L002", None, headers={"User-Agent": "test@example.com"}))
    assert evidence.status_code == "no_web"
