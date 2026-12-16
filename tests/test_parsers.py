from datetime import timezone

import pytest
from afterimage.parsers import parse_json_line, parse_text_line

def test_parse_json_event_normalizes_fields():
    event = parse_json_line('{"timestamp":"2026-01-01T10:00:00Z","level":"error","message":"timeout","traceId":"abc","service":"api","region":"eu"}', "app.jsonl", 1)
    assert event.timestamp.tzinfo == timezone.utc
    assert event.level == "ERROR" and event.trace_id == "abc"
    assert event.attributes == {"region": "eu"}

def test_parse_json_rejects_non_object():
    with pytest.raises(ValueError, match="object"):
        parse_json_line("[1, 2]", "app.jsonl", 1)

def test_parse_text_line():
    event = parse_text_line("2026-01-01 10:00:00 ERROR gateway: upstream timeout", "app.log", 4)
    assert event.source == "gateway" and event.message == "upstream timeout"
    assert event.level == "ERROR" and event.event_id == "app.log:4"
