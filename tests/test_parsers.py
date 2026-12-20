from datetime import timezone

import pytest

from afterimage.causal import build_causal_links
from afterimage.parsers import parse_files, parse_json_line, parse_text_line, parse_timestamp


def test_parse_json_event_normalizes_fields():
    event = parse_json_line(
        '{"timestamp":"2026-01-01T10:00:00Z","level":"error","message":"timeout",'
        '"traceId":"abc","service":"api","region":"eu"}',
        "app.jsonl",
        1,
    )
    assert event.timestamp.tzinfo == timezone.utc
    assert event.level == "ERROR" and event.trace_id == "abc"
    assert event.attributes == {"region": "eu"}


def test_parse_json_rejects_non_object():
    with pytest.raises(ValueError, match="object"):
        parse_json_line("[1, 2]", "app.jsonl", 1)


def test_parse_text_line():
    event = parse_text_line(
        "2026-01-01 10:00:00 ERROR gateway: upstream timeout",
        "app.log",
        4,
    )
    assert event.source == "gateway" and event.message == "upstream timeout"
    assert event.level == "ERROR" and event.event_id == "app.log:4"


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf"), True, 10**1000],
)
def test_parse_timestamp_rejects_non_finite_boolean_and_unrepresentable_values(value):
    with pytest.raises(ValueError, match="timestamp"):
        parse_timestamp(value)


def test_parse_timestamp_accepts_unix_milliseconds():
    parsed = parse_timestamp(1_767_225_600_000)
    assert parsed.isoformat() == "2026-01-01T00:00:00+00:00"


def test_same_basename_files_keep_distinct_event_identity(tmp_path):
    first_dir = tmp_path / "service-a"
    second_dir = tmp_path / "service-b"
    first_dir.mkdir()
    second_dir.mkdir()
    first = first_dir / "events.jsonl"
    second = second_dir / "events.jsonl"
    first.write_text(
        '{"timestamp":"2026-01-01T00:00:00Z","message":"request received","trace_id":"trace-1","service":"gateway"}\\n',
        encoding="utf-8",
    )
    second.write_text(
        '{"timestamp":"2026-01-01T00:00:01Z","message":"request handled","trace_id":"trace-1","service":"worker"}\\n',
        encoding="utf-8",
    )

    events, errors = parse_files([first, second])

    assert errors == []
    assert len(events) == 2
    assert events[0].event_id != events[1].event_id
    links = build_causal_links(events)
    assert len(links) == 1
    assert links[0]["from"] == events[0].event_id
    assert links[0]["to"] == events[1].event_id
