# AFTERIMAGE

[![CI](https://github.com/vantacorehq/afterimage/actions/workflows/ci.yml/badge.svg)](https://github.com/vantacorehq/afterimage/actions/workflows/ci.yml) [![Demo GIF](https://img.shields.io/badge/demo-live%20CLI%20GIF-7aaeff)](https://github.com/vantacorehq/afterimage/tree/demo-media/docs/media)

**Incident reconstruction for noisy, fragmented logs.**

![Afterimage CLI walkthrough](https://raw.githubusercontent.com/vantacorehq/afterimage/demo-media/docs/media/afterimage-cli.gif)



Afterimage turns independent application log files into a correlated incident timeline. It normalizes records, groups events by trace and request identifiers, detects temporal gaps and concentrated failures, and produces a self-contained HTML report that opens locally.

## Capabilities

- JSON objects, JSON arrays, JSONL, and timestamped plaintext ingestion.
- UTC-aware timestamps, normalized severity, stable event IDs, and preserved custom attributes.
- Cross-service correlation by trace ID and request ID.
- Ordered event-flow reconstruction with shared-context evidence and cross-service transition metrics.
- Detection of error bursts, per-source telemetry gaps, and elevated error ratios.
- Service-level health summaries, normalized recurring-failure fingerprints, and trace-duration statistics.
- Standalone HTML report with anomaly summaries and interactive timeline filtering.
- Strict ingestion mode and machine-readable CLI summaries.
- Local-first processing: no server, external assets, or telemetry upload.

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
afterimage analyze examples/sample.jsonl --output incident.html
```

Open `incident.html` in a browser. It is a single self-contained file.

Windows activation: `.venv\\Scripts\\activate`.

## CLI

```bash
afterimage analyze service-a.jsonl service-b.log \
  --gap-threshold 45 --burst-window 12 --burst-min-errors 4 \
  --output reports/incident.html --json-summary
```

Options: `-o/--output`, `--strict`, `--gap-threshold`, `--burst-window`, `--burst-min-errors`, and `--json-summary`.

JSON records accept `timestamp` (also `time` / `@timestamp`), `message` (also `msg`), `level` (also `severity`), plus optional `source`, `service`, `trace_id`, and `request_id`. Camel-case trace/request IDs are recognized. Numeric timestamps are Unix seconds; millisecond epochs are detected automatically. Unrecognized fields are retained as attributes.

Plaintext format:

```text
2026-12-01 10:00:00 ERROR gateway: upstream timeout
```

Malformed lines are reported and skipped by default. Use `--strict` to fail immediately.

## Development

```bash
python -m pip install -e ".[dev]"
ruff check .
mypy src/afterimage
pytest --cov=afterimage --cov-report=term-missing
```

GitHub Actions runs linting, strict typing, and tests on Python 3.11–3.13.

## Pipeline

1. Parsers convert source records into immutable typed events.
2. The engine orders events and builds trace/request correlation groups.
3. Detection passes identify temporal and severity patterns.
4. Service diagnostics aggregate error ratios, repeated failure signatures, and trace durations.
5. The renderer embeds the analysis in a standalone report.

## License

MIT.
