"""Derive ordered causal edges from shared trace and request identifiers."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from .models import Event


def build_causal_links(events: list[Event]) -> list[dict[str, Any]]:
    """Connect consecutive events sharing a trace or request identifier.

    Edges are evidence of shared correlation context and temporal order, not proof
    that one event caused another.
    """
    memberships: dict[tuple[str, str], list[Event]] = defaultdict(list)
    for event in events:
        if event.trace_id:
            memberships[("trace", event.trace_id)].append(event)
        if event.request_id:
            memberships[("request", event.request_id)].append(event)

    edges: dict[tuple[str, str], dict[str, Any]] = {}
    for (kind, correlation_id), members in sorted(memberships.items()):
        ordered = sorted(members, key=lambda item: (item.timestamp, item.event_id))
        for previous, current in zip(ordered, ordered[1:]):
            if previous.event_id == current.event_id:
                continue
            key = (previous.event_id, current.event_id)
            edge = edges.setdefault(key, {
                "from": previous.event_id,
                "to": current.event_id,
                "shared_context": [],
                "elapsed_seconds": max(
                    0.0, (current.timestamp - previous.timestamp).total_seconds()
                ),
                "from_service": previous.service or previous.source,
                "to_service": current.service or current.source,
                "cross_service": (previous.service or previous.source)
                != (current.service or current.source),
            })
            edge["shared_context"].append({"kind": kind, "id": correlation_id})

    return sorted(
        edges.values(),
        key=lambda edge: (edge["elapsed_seconds"], edge["from"], edge["to"]),
    )
