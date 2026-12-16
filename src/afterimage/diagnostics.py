"""Service-level diagnostics and recurring failure fingerprints."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any

from .models import Event

_ERROR_LEVELS = {"ERROR", "CRITICAL", "FATAL"}
_UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f-]{27,}\b", re.IGNORECASE)
_HEX = re.compile(r"\b0x[0-9a-f]+\b", re.IGNORECASE)
_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_NUMBER = re.compile(r"\b\d+(?:\.\d+)?\b")
_SPACE = re.compile(r"\s+")


def fingerprint(message: str) -> str:
    """Normalize volatile values so repeated failures share one signature."""
    value = message.lower()
    value = _UUID.sub("<uuid>", value)
    value = _HEX.sub("<hex>", value)
    value = _IP.sub("<ip>", value)
    value = _NUMBER.sub("<n>", value)
    return _SPACE.sub(" ", value).strip()


def build_diagnostics(events: list[Event]) -> dict[str, Any]:
    """Summarize service health, recurring failures, and trace durations."""
    services: dict[str, list[Event]] = defaultdict(list)
    failures: Counter[tuple[str, str]] = Counter()
    failure_examples: dict[tuple[str, str], str] = {}
    traces: dict[str, list[Event]] = defaultdict(list)

    for event in events:
        service = event.service or event.source
        services[service].append(event)
        if event.level in _ERROR_LEVELS:
            signature = (service, fingerprint(event.message))
            failures[signature] += 1
            failure_examples.setdefault(signature, event.message)
        if event.trace_id:
            traces[event.trace_id].append(event)

    service_rows: list[dict[str, Any]] = []
    for name, items in sorted(services.items()):
        errors = sum(item.level in _ERROR_LEVELS for item in items)
        service_rows.append({
            "name": name,
            "events": len(items),
            "errors": errors,
            "error_ratio": round(errors / len(items), 4),
            "sources": sorted({item.source for item in items}),
            "first_seen": min(item.timestamp for item in items).isoformat(),
            "last_seen": max(item.timestamp for item in items).isoformat(),
        })

    recurring = [
        {"service": service, "signature": signature, "count": count,
         "example": failure_examples[(service, signature)]}
        for (service, signature), count in failures.most_common(10)
        if count > 1
    ]

    trace_durations: list[float] = []
    for items in traces.values():
        if len(items) > 1:
            ordered = sorted(items, key=lambda item: item.timestamp)
            trace_durations.append((ordered[-1].timestamp - ordered[0].timestamp).total_seconds())

    return {
        "services": service_rows,
        "recurring_failures": recurring,
        "trace_count": len(traces),
        "multi_event_traces": sum(len(items) > 1 for items in traces.values()),
        "trace_duration_seconds": {
            "count": len(trace_durations),
            "max": max(trace_durations, default=0.0),
            "mean": round(sum(trace_durations) / len(trace_durations), 3) if trace_durations else 0.0,
        },
    }
