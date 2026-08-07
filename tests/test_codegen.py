import pytest
from app.codegen import clean_and_format_html, generate_fallback_html

def test_clean_html_with_markdown_fences():
    raw_code = "```html\n<!DOCTYPE html><html><head><title>Test</title></head><body><h1>Hello</h1></body></html>\n```"
    cleaned = clean_and_format_html(raw_code)
    assert "<!DOCTYPE html>" in cleaned
    assert "<h1>" in cleaned
    assert "```" not in cleaned

def test_unclosed_html_tags_repair():
    raw_code = "<div><h1>Title<p>Paragraph without closing tags"
    cleaned = clean_and_format_html(raw_code)
    assert "<!DOCTYPE html>" in cleaned
    assert "<html>" in cleaned
    assert "<body>" in cleaned

def test_fallback_html_generation_vanilla():
    json_data = {
        "page_title": "Sample Landing Page",
        "components": [
            {"type": "navbar", "label": "My Brand"},
            {"type": "hero", "label": "Welcome"},
            {"type": "button", "label": "Subscribe"}
        ]
    }
    html = generate_fallback_html(json_data, framework="html_css")
    assert "<!DOCTYPE html>" in html
    assert "Sample Landing Page" in html
    assert "My Brand" in html
    assert "Subscribe" in html
    assert "<style>" in html

def test_fallback_html_generation_tailwind():
    json_data = {
        "page_title": "Tailwind Page",
        "components": [{"type": "card", "label": "Card Item"}]
    }
    html = generate_fallback_html(json_data, framework="tailwind")
    assert "cdn.tailwindcss.com" in html
    assert "Card Item" in html
