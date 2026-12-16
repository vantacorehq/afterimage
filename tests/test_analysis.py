from datetime import datetime, timedelta, timezone

import pytest
from afterimage.analysis import correlate, detect_anomalies
from afterimage.models import Event

def event(i, seconds, level="INFO", source="api", trace=None):
    return Event(datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds),
        source, level, f"event {i}", str(i), trace_id=trace)

def test_correlates_trace_and_request_ids():
    now = datetime.now(timezone.utc)
    items = [Event(now, "api", "INFO", "a", "1", trace_id="t1"),
             Event(now, "worker", "INFO", "b", "2", trace_id="t1", request_id="r1")]
    groups = correlate(items)
    assert groups["trace:t1"] == ["1", "2"] and groups["request:r1"] == ["2"]

def test_detects_error_burst():
    found = detect_anomalies([event(i, i, "ERROR") for i in range(5)],
        burst_window_seconds=10, burst_min_errors=5)
    assert any(item.kind == "error_burst" for item in found)

def test_detects_source_gap():
    found = detect_anomalies([event(1, 0), event(2, 90)], gap_threshold_seconds=30)
    assert any(item.kind == "temporal_gap" for item in found)

def test_rejects_invalid_thresholds():
    with pytest.raises(ValueError):
        detect_anomalies([], gap_threshold_seconds=0)
