"""Event correlation and deterministic anomaly detection."""
from __future__ import annotations
from collections import Counter, defaultdict
from .models import Anomaly, Event

def correlate(events: list[Event]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = defaultdict(list)
    for event in events:
        if event.trace_id:
            groups[f"trace:{event.trace_id}"].append(event.event_id)
        if event.request_id:
            groups[f"request:{event.request_id}"].append(event.event_id)
    return dict(sorted(groups.items()))

def detect_anomalies(events: list[Event], gap_threshold_seconds: float = 30.0,
                     burst_window_seconds: float = 10.0, burst_min_errors: int = 5) -> list[Anomaly]:
    if gap_threshold_seconds <= 0 or burst_window_seconds <= 0 or burst_min_errors < 2:
        raise ValueError("thresholds must be positive and burst_min_errors must be at least 2")
    ordered = sorted(events, key=lambda e: e.timestamp)
    anomalies: list[Anomaly] = []
    failures = [e for e in ordered if e.level in {"ERROR", "CRITICAL", "FATAL"}]
    window: list[Event] = []
    for event in failures:
        window = [item for item in window
                  if (event.timestamp - item.timestamp).total_seconds() <= burst_window_seconds]
        window.append(event)
        if len(window) == burst_min_errors:
            anomalies.append(Anomaly("error_burst", "high",
                f"Error burst: {len(window)} failures in {burst_window_seconds:g}s",
                f"Concentrated errors across {len({e.source for e in window})} source(s).",
                tuple(e.event_id for e in window)))
    by_source: dict[str, list[Event]] = defaultdict(list)
    for event in ordered:
        by_source[event.source].append(event)
    for source, items in by_source.items():
        for previous, current in zip(items, items[1:], strict=False):
            gap = (current.timestamp - previous.timestamp).total_seconds()
            if gap > gap_threshold_seconds:
                anomalies.append(Anomaly("temporal_gap", "medium",
                    f"Telemetry gap in {source}: {gap:.1f}s",
                    f"No event from {source!r} between {previous.timestamp.isoformat()} and {current.timestamp.isoformat()}.",
                    (previous.event_id, current.event_id)))
    counts = Counter(e.level for e in ordered)
    errors = counts.get("ERROR", 0) + counts.get("CRITICAL", 0) + counts.get("FATAL", 0)
    if len(ordered) >= 4 and errors / len(ordered) >= 0.25:
        anomalies.append(Anomaly("high_error_ratio", "high", f"Elevated error ratio: {errors / len(ordered):.0%}",
            f"{errors} error-level events among {len(ordered)} total events.",
            tuple(e.event_id for e in failures)))
    return sorted(anomalies, key=lambda a: ({"high": 0, "medium": 1, "low": 2}.get(a.severity, 3), a.kind))
