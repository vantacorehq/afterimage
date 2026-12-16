from datetime import datetime, timedelta, timezone

from afterimage.diagnostics import build_diagnostics, fingerprint
from afterimage.engine import reconstruct
from afterimage.models import Event


def make_event(
    event_id: str,
    second: int,
    message: str,
    *,
    level: str = "INFO",
    service: str = "orders",
    trace_id: str | None = None,
) -> Event:
    return Event(
        timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=second),
        source=f"{service}-api",
        level=level,
        message=message,
        event_id=event_id,
        service=service,
        trace_id=trace_id,
    )


def test_fingerprint_masks_volatile_values() -> None:
    assert fingerprint("Timeout for order 123 at 10.0.0.8") == fingerprint(
        "Timeout for order 987 at 10.0.0.9"
    )


def test_diagnostics_reports_service_health_and_repeated_failures() -> None:
    events = [
        make_event("1", 0, "database timeout for order 123", level="ERROR"),
        make_event("2", 2, "database timeout for order 456", level="ERROR"),
        make_event("3", 3, "request accepted"),
    ]

    result = build_diagnostics(events)

    assert result["services"][0]["name"] == "orders"
    assert result["services"][0]["events"] == 3
    assert result["services"][0]["errors"] == 2
    assert result["recurring_failures"][0]["count"] == 2


def test_trace_duration_is_calculated_from_event_timestamps() -> None:
    events = [
        make_event("1", 1, "started", trace_id="trace-1"),
        make_event("2", 7, "finished", trace_id="trace-1"),
        make_event("3", 8, "unrelated", trace_id="trace-2"),
    ]

    result = reconstruct(events).metadata["diagnostics"]

    assert result["trace_count"] == 2
    assert result["multi_event_traces"] == 1
    assert result["trace_duration_seconds"] == {"count": 1, "max": 6.0, "mean": 6.0}


def test_empty_incident_has_empty_diagnostics() -> None:
    diagnostics = reconstruct([]).metadata["diagnostics"]

    assert diagnostics["services"] == []
    assert diagnostics["recurring_failures"] == []
    assert diagnostics["trace_duration_seconds"]["count"] == 0
