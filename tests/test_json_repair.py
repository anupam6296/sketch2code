import pytest
from app.codegen import repair_and_parse_json

def test_clean_valid_json():
    raw_json = '{"page_title": "Test Page", "components": [{"type": "navbar", "label": "Logo"}]}'
    parsed, was_repaired = repair_and_parse_json(raw_json)
    assert parsed["page_title"] == "Test Page"
    assert parsed["components"][0]["type"] == "navbar"
    assert was_repaired is False

def test_markdown_wrapped_json():
    raw_json = '```json\n{"page_title": "Markdown Page", "components": []}\n```'
    parsed, was_repaired = repair_and_parse_json(raw_json)
    assert parsed["page_title"] == "Markdown Page"

def test_malformed_json_with_trailing_comma():
    raw_json = '{"page_title": "Malformed", "components": [{"type": "button", "label": "Click",}],}'
    parsed, was_repaired = repair_and_parse_json(raw_json)
    assert parsed["page_title"] == "Malformed"
    assert was_repaired is True

def test_json_with_unclosed_quotes():
    raw_json = '{"page_title": "Unclosed Quote, "components": []}'
    parsed, was_repaired = repair_and_parse_json(raw_json)
    assert "page_title" in parsed
    assert was_repaired is True

def test_garbage_text_fallback():
    raw_json = 'This is invalid output from a small model without json'
    parsed, was_repaired = repair_and_parse_json(raw_json)
    assert "page_title" in parsed
    assert len(parsed["components"]) > 0
    assert was_repaired is True
