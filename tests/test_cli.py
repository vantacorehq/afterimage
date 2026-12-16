from pathlib import Path

from afterimage.cli import main


def test_analyze_command_writes_report_and_json_summary(tmp_path: Path, capsys):
    source = tmp_path / "events.jsonl"
    source.write_text(
        '{"timestamp":"2026-01-01T00:00:00Z","level":"INFO","source":"api","message":"accepted"}\n'
        '{"timestamp":"2026-01-01T00:00:01Z","level":"ERROR","source":"api","message":"failed"}\n',
        encoding="utf-8",
    )
    output = tmp_path / "reports" / "incident.html"

    exit_code = main(["analyze", str(source), "--output", str(output), "--json-summary"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert '"events": 2' in captured.out
    assert output.is_file()
    assert "Event timeline" in output.read_text(encoding="utf-8")


def test_analyze_command_returns_error_for_missing_input(tmp_path: Path, capsys):
    missing = tmp_path / "missing.jsonl"

    exit_code = main(["analyze", str(missing)])

    assert exit_code == 2
    assert "not found" in capsys.readouterr().err
