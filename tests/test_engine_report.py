from datetime import datetime, timezone

from afterimage.engine import reconstruct
from afterimage.models import Event
from afterimage.report import render_html

def test_reconstruction_sorts_events_and_reports_metadata():
    later = Event(datetime(2026, 1, 1, 0, 0, 2, tzinfo=timezone.utc), "api", "INFO", "later", "2")
    earlier = Event(datetime(2026, 1, 1, 0, 0, 1, tzinfo=timezone.utc), "api", "INFO", "earlier", "1")
    incident = reconstruct([later, earlier])
    assert [e.event_id for e in incident.events] == ["1", "2"]
    assert incident.metadata["event_count"] == 2

def test_html_report_escapes_untrusted_log_content():
    item = Event(datetime.now(timezone.utc), "<api>", "INFO", "<script>alert(1)</script>", "1")
    html = render_html(reconstruct([item]))
    assert "<script>alert(1)</script>" not in html
    assert "const data=" in html and "Event timeline" in html
