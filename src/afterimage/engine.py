"""Incident reconstruction pipeline."""
from __future__ import annotations

from collections import Counter

from .causal import build_causal_links, build_service_graph

from .analysis import correlate, detect_anomalies
from .diagnostics import build_diagnostics
from .models import Event, Incident


def reconstruct(
    events: list[Event],
    gap_threshold_seconds: float = 30.0,
    burst_window_seconds: float = 10.0,
    burst_min_errors: int = 5,
) -> Incident:
    """Build a deterministic incident view from normalized events."""
    ordered = sorted(events, key=lambda e: (e.timestamp, e.event_id))
    groups = correlate(ordered)
    causal_links = build_causal_links(ordered)
    service_graph = build_service_graph(causal_links)
    levels = Counter(event.level for event in ordered)
    metadata = {
        "event_count": len(ordered),
        "source_count": len({event.source for event in ordered}),
        "level_counts": dict(sorted(levels.items())),
        "correlation_group_count": len(groups),
        "causal_links": causal_links,
        "cross_service_links": sum(link["cross_service"] for link in causal_links),
        "service_graph": service_graph,
        "diagnostics": build_diagnostics(ordered),
    }
    return Incident(
        ordered,
        detect_anomalies(
            ordered,
            gap_threshold_seconds,
            burst_window_seconds,
            burst_min_errors,
        ),
        groups,
        metadata,
    )
