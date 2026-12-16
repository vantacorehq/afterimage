from datetime import datetime, timedelta, timezone

from afterimage.causal import build_causal_links
from afterimage.engine import reconstruct
from afterimage.models import Event


def event(event_id, second, *, source, trace=None, request=None, service=None):
    return Event(
        timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=second),
        source=source,
        level="INFO",
        message=event_id,
        event_id=event_id,
        trace_id=trace,
        request_id=request,
        service=service,
    )


def test_builds_ordered_cross_service_trace_edges():
    events = [
        event("db", 4, source="db", trace="t-1", service="database"),
        event("api", 1, source="api", trace="t-1", service="gateway"),
        event("worker", 7, source="worker", trace="t-1", service="worker"),
    ]

    links = build_causal_links(events)

    assert [(link["from"], link["to"]) for link in links] == [
        ("api", "db"),
        ("db", "worker"),
    ]
    assert all(link["cross_service"] for link in links)
    assert [link["elapsed_seconds"] for link in links] == [3.0, 3.0]


def test_merges_trace_and_request_evidence_for_same_edge():
    events = [
        event("a", 0, source="api", trace="trace-1", request="req-1"),
        event("b", 1, source="worker", trace="trace-1", request="req-1"),
    ]

    links = build_causal_links(events)

    assert len(links) == 1
    assert {item["kind"] for item in links[0]["shared_context"]} == {"trace", "request"}


def test_unrelated_events_do_not_create_causal_edges():
    assert build_causal_links([
        event("a", 0, source="api"),
        event("b", 1, source="worker"),
    ]) == []


def test_reconstruction_exposes_causal_links_in_metadata():
    incident = reconstruct([
        event("a", 0, source="api", trace="t", service="gateway"),
        event("b", 2, source="worker", trace="t", service="worker"),
    ])

    assert incident.metadata["cross_service_links"] == 1
    assert incident.metadata["causal_links"][0]["from"] == "a"
    assert incident.metadata["causal_links"][0]["to"] == "b"
