from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

from afterimage.engine import reconstruct
from afterimage.parsers import parse_file

EVENTS = 20_000
SAMPLES = 21


def percentile(values: list[int], percent: int) -> int:
    ordered = sorted(values)
    return ordered[((len(ordered) - 1) * percent + 99) // 100]


def report(name: str, values: list[int], operations: int) -> None:
    p50 = percentile(values, 50)
    p99 = percentile(values, 99)
    print(
        f"{name}: throughput_p50={operations * 1e9 / p50:.0f} events/s "
        f"latency_p50={p50 / operations / 1e3:.3f} us/event "
        f"latency_p99={p99 / operations / 1e3:.3f} us/event"
    )


def main() -> None:
    records = [
        {
            "timestamp": f"2026-12-30T09:{(index // 60) % 60:02d}:{index % 60:02d}Z",
            "level": "ERROR" if index % 17 == 0 else "INFO",
            "message": f"deterministic trace event {index}",
            "source": f"service-{index % 12}",
            "service": f"service-{index % 12}",
            "trace_id": f"trace-{index % 1_000}",
            "request_id": f"request-{index % 500}",
        }
        for index in range(EVENTS)
    ]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "events.jsonl"
        path.write_text(
            "".join(json.dumps(record, separators=(",", ":")) + "\n" for record in records),
            encoding="utf-8",
        )

        parse_samples = []
        parsed_events = []
        for _ in range(SAMPLES):
            started = time.perf_counter_ns()
            parsed_events, errors = parse_file(path)
            parse_samples.append(time.perf_counter_ns() - started)
            if errors or len(parsed_events) != EVENTS:
                raise RuntimeError("parser did not return the complete deterministic fixture")
        report("jsonl-parse", parse_samples, EVENTS)

        analysis_samples = []
        for _ in range(SAMPLES):
            started = time.perf_counter_ns()
            incident = reconstruct(parsed_events)
            analysis_samples.append(time.perf_counter_ns() - started)
            if incident.metadata["event_count"] != EVENTS:
                raise RuntimeError("analysis event count mismatch")
        report("incident-reconstruction", analysis_samples, EVENTS)


if __name__ == "__main__":
    main()
