"""Typed event and analysis models."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any

@dataclass(frozen=True, slots=True)
class Event:
    timestamp: datetime
    source: str
    level: str
    message: str
    event_id: str
    trace_id: str | None = None
    request_id: str | None = None
    service: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["timestamp"] = self.timestamp.isoformat()
        return data

@dataclass(frozen=True, slots=True)
class Anomaly:
    kind: str
    severity: str
    title: str
    detail: str
    event_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

@dataclass(slots=True)
class Incident:
    events: list[Event]
    anomalies: list[Anomaly]
    groups: dict[str, list[str]]
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def start(self) -> datetime | None:
        return min((e.timestamp for e in self.events), default=None)

    @property
    def end(self) -> datetime | None:
        return max((e.timestamp for e in self.events), default=None)

    def to_dict(self) -> dict[str, Any]:
        return {
            "events": [event.to_dict() for event in self.events],
            "anomalies": [item.to_dict() for item in self.anomalies],
            "groups": self.groups, "metadata": self.metadata,
            "start": self.start.isoformat() if self.start else None,
            "end": self.end.isoformat() if self.end else None,
        }
