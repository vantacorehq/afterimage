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


def test_service_graph_aggregates_transitions_and_latency_deterministically():
    from afterimage.causal import build_service_graph

    links = [
        {
            "from": "a1", "to": "b1", "from_service": "gateway",
            "to_service": "worker", "elapsed_seconds": 2.0,
            "shared_context": [{"kind": "trace", "id": "t1"}],
        },
        {
            "from": "a2", "to": "b2", "from_service": "gateway",
            "to_service": "worker", "elapsed_seconds": 4.0,
            "shared_context": [
                {"kind": "trace", "id": "t2"},
                {"kind": "request", "id": "r2"},
            ],
        },
        {
            "from": "b2", "to": "c1", "from_service": "worker",
            "to_service": "database", "elapsed_seconds": 1.0,
            "shared_context": [{"kind": "request", "id": "r3"}],
        },
    ]

    graph = build_service_graph(links)

    assert [node["name"] for node in graph["nodes"]] == [
        "database", "gateway", "worker",
    ]
    assert graph["edges"][0]["from"] == "gateway"
    assert graph["edges"][0]["to"] == "worker"
    assert graph["edges"][0]["transition_count"] == 2
    assert graph["edges"][0]["mean_elapsed_seconds"] == 3.0
    assert graph["edges"][0]["max_elapsed_seconds"] == 4.0
    assert graph["edges"][0]["trace_count"] == 2
    assert graph["edges"][0]["request_count"] == 1
    assert graph["nodes"][1]["outgoing"] == 2
    assert graph["nodes"][2]["incoming"] == 2


def test_service_graph_handles_empty_links():
    from afterimage.causal import build_service_graph

    assert build_service_graph([]) == {"nodes": [], "edges": []}


def test_reconstruction_exposes_service_graph():
    incident = reconstruct([
        event("a", 0, source="api", trace="t", service="gateway"),
        event("b", 2, source="worker", trace="t", service="worker"),
    ])

    graph = incident.metadata["service_graph"]
    assert graph["nodes"][0]["name"] == "gateway"
    assert graph["edges"][0]["transition_count"] == 1
