"""JSON, JSONL, and timestamped plaintext log parsers."""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .models import Event

_TEXT_PATTERN = re.compile(
    r"^(?P<timestamp>\S+\s+\S+)\s+(?P<level>TRACE|DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL)\s+"
    r"(?P<source>[^:]+):\s*(?P<message>.*)$",
    re.IGNORECASE,
)


def parse_timestamp(value: Any) -> datetime:
    if isinstance(value, bool):
        raise ValueError("timestamp must not be boolean")
    if isinstance(value, (int, float)):
        try:
            stamp = float(value)
        except (OverflowError, ValueError) as exc:
            raise ValueError("timestamp is outside the supported range") from exc
        if not math.isfinite(stamp):
            raise ValueError("timestamp must be finite")
        if abs(stamp) > 10_000_000_000:
            stamp /= 1000
        try:
            return datetime.fromtimestamp(stamp, tz=timezone.utc)
        except (OverflowError, OSError, ValueError) as exc:
            raise ValueError("timestamp is outside the supported range") from exc
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string or Unix number")
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _optional(value: Any) -> str | None:
    return str(value) if value not in (None, "") else None


def _event_from_mapping(item: dict[str, Any], source: str, line: int) -> Event:
    timestamp = parse_timestamp(item.get("timestamp", item.get("time", item.get("@timestamp"))))
    message = str(item.get("message", item.get("msg", ""))).strip()
    if not message:
        raise ValueError("event message is empty")
    reserved = {
        "timestamp",
        "time",
        "@timestamp",
        "message",
        "msg",
        "level",
        "severity",
        "trace_id",
        "traceId",
        "request_id",
        "requestId",
        "service",
        "source",
        "event_id",
        "id",
    }
    return Event(
        timestamp=timestamp,
        source=str(item.get("source") or item.get("logger") or source),
        level=str(item.get("level") or item.get("severity") or "INFO").upper(),
        message=message,
        event_id=str(item.get("event_id") or item.get("id") or f"{Path(source).name}:{line}"),
        trace_id=_optional(item.get("trace_id", item.get("traceId"))),
        request_id=_optional(item.get("request_id", item.get("requestId"))),
        service=_optional(item.get("service")),
        attributes={k: v for k, v in item.items() if k not in reserved},
    )


def parse_json_line(raw: str, source: str, line: int) -> Event:
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("JSON log record must be an object")
    return _event_from_mapping(data, source, line)


def parse_text_line(raw: str, source: str, line: int) -> Event:
    match = _TEXT_PATTERN.match(raw.strip())
    if not match:
        raise ValueError("line does not match timestamp LEVEL source: message")
    fields = match.groupdict()
    stamp = datetime.strptime(fields["timestamp"], "%Y-%m-%d %H:%M:%S").replace(
        tzinfo=timezone.utc
    )
    return Event(
        stamp,
        fields["source"].strip(),
        fields["level"].upper().replace("WARNING", "WARN"),
        fields["message"].strip(),
        f"{Path(source).name}:{line}",
    )


def parse_file(path: str | Path, strict: bool = False) -> tuple[list[Event], list[str]]:
    """Parse JSON documents, JSONL records, and timestamped plaintext logs."""
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8-sig")
    events: list[Event] = []
    errors: list[str] = []

    stripped = text.lstrip()
    if stripped.startswith(("[", "{")):
        try:
            document = json.loads(text)
        except json.JSONDecodeError:
            document = None
        if isinstance(document, dict):
            try:
                return [_event_from_mapping(document, str(file_path), 1)], []
            except (ValueError, TypeError) as exc:
                message = f"{file_path}:1: {exc}"
                if strict:
                    raise ValueError(message) from exc
                return [], [message]
        if isinstance(document, list):
            for index, item in enumerate(document, 1):
                try:
                    if not isinstance(item, dict):
                        raise ValueError("JSON array entries must be objects")
                    events.append(_event_from_mapping(item, str(file_path), index))
                except (ValueError, TypeError) as exc:
                    message = f"{file_path}:{index}: {exc}"
                    if strict:
                        raise ValueError(message) from exc
                    errors.append(message)
            return events, errors

    for line_number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        try:
            event = (
                parse_json_line(raw, str(file_path), line_number)
                if raw.lstrip().startswith("{")
                else parse_text_line(raw, str(file_path), line_number)
            )
            events.append(event)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            message = f"{file_path}:{line_number}: {exc}"
            if strict:
                raise ValueError(message) from exc
            errors.append(message)
    return events, errors


def parse_files(paths: Iterable[str | Path], strict: bool = False) -> tuple[list[Event], list[str]]:
    events: list[Event] = []
    errors: list[str] = []
    for path in paths:
        parsed, issues = parse_file(path, strict)
        events.extend(parsed)
        errors.extend(issues)
    return sorted(events, key=lambda e: (e.timestamp, e.event_id)), errors
