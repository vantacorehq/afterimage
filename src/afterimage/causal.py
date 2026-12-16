"""Derive ordered event links and service-level dependency summaries."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from .models import Event


def build_causal_links(events: list[Event]) -> list[dict[str, Any]]:
    """Connect consecutive events sharing trace or request identifiers.

    Edges represent shared correlation evidence and temporal order, not proof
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
        for previous, current in zip(ordered, ordered[1:], strict=False):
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


def build_service_graph(links: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Aggregate event links into a deterministic directed service graph."""
    nodes: dict[str, dict[str, Any]] = {}
    edges: dict[tuple[str, str], dict[str, Any]] = {}

    for link in links:
        source = str(link["from_service"])
        target = str(link["to_service"])
        for name in (source, target):
            nodes.setdefault(name, {
                "name": name, "incoming": 0, "outgoing": 0, "transitions": 0,
            })
        nodes[source]["outgoing"] += 1
        nodes[target]["incoming"] += 1
        key = (source, target)
        edge = edges.setdefault(key, {
            "from": source,
            "to": target,
            "transition_count": 0,
            "total_elapsed_seconds": 0.0,
            "max_elapsed_seconds": 0.0,
            "trace_count": 0,
            "request_count": 0,
            "event_pairs": [],
        })
        elapsed = float(link["elapsed_seconds"])
        edge["transition_count"] += 1
        edge["total_elapsed_seconds"] += elapsed
        edge["max_elapsed_seconds"] = max(edge["max_elapsed_seconds"], elapsed)
        contexts = link.get("shared_context", [])
        edge["trace_count"] += sum(item["kind"] == "trace" for item in contexts)
        edge["request_count"] += sum(item["kind"] == "request" for item in contexts)
        edge["event_pairs"].append([link["from"], link["to"]])

    for edge in edges.values():
        count = edge["transition_count"]
        edge["mean_elapsed_seconds"] = edge["total_elapsed_seconds"] / count
        edge["total_elapsed_seconds"] = round(edge["total_elapsed_seconds"], 6)
        edge["mean_elapsed_seconds"] = round(edge["mean_elapsed_seconds"], 6)
        edge["max_elapsed_seconds"] = round(edge["max_elapsed_seconds"], 6)
        edge["event_pairs"].sort()

    for node in nodes.values():
        node["transitions"] = node["incoming"] + node["outgoing"]

    return {
        "nodes": sorted(nodes.values(), key=lambda node: node["name"]),
        "edges": sorted(
            edges.values(),
            key=lambda edge: (-edge["transition_count"], edge["from"], edge["to"]),
        ),
    }
