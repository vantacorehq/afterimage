import json

from afterimage.parsers import parse_file


def test_parse_json_array_document(tmp_path):
    path = tmp_path / "events.json"
    path.write_text(
        json.dumps([
            {"timestamp": "2026-01-01T00:00:00Z", "message": "started"},
            {"timestamp": "2026-01-01T00:00:01Z", "message": "finished"},
        ]),
        encoding="utf-8",
    )

    events, errors = parse_file(path)

    assert errors == []
    assert [event.message for event in events] == ["started", "finished"]


def test_parse_pretty_printed_json_object(tmp_path):
    path = tmp_path / "event.json"
    path.write_text(
        '{\n  "timestamp": "2026-01-01T00:00:00Z",\n  "message": "ready"\n}',
        encoding="utf-8",
    )

    events, errors = parse_file(path)

    assert errors == []
    assert len(events) == 1
    assert events[0].message == "ready"


def test_json_array_reports_invalid_entries_without_dropping_valid_events(tmp_path):
    path = tmp_path / "mixed.json"
    path.write_text(
        '[{"timestamp":"2026-01-01T00:00:00Z","message":"ok"}, 7]',
        encoding="utf-8",
    )

    events, errors = parse_file(path)

    assert [event.message for event in events] == ["ok"]
    assert len(errors) == 1
    assert "entries must be objects" in errors[0]
