"""Create a real CLI walkthrough GIF from the bundled sample and live program output."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1280, 720
BG, PANEL, TEXT, MUTED, ACCENT, RED, AMBER = "#080d18", "#111a2b", "#e8eef8", "#91a0bb", "#75b9ff", "#ff6b80", "#ffc46b"


def font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/Library/Fonts/Menlo.ttc",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def frame(title: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((34, 30, WIDTH - 34, HEIGHT - 30), radius=22, fill=PANEL, outline="#293750", width=2)
    draw.text((72, 62), "AFTERIMAGE", font=font(34), fill=TEXT)
    draw.text((72, 112), title, font=font(23), fill=ACCENT)
    draw.text((72, 154), subtitle, font=font(16), fill=MUTED)
    draw.line((72, 194, WIDTH - 72, 194), fill="#293750", width=2)
    return image, draw


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="afterimage-demo-") as temporary:
        report = Path(temporary) / "incident.html"
        command = [
            sys.executable, "-m", "afterimage.cli", "analyze",
            "examples/sample.jsonl", "--output", str(report), "--json-summary",
        ]
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=True)
        summary = result.stdout.strip().splitlines()

        first, draw = frame("01 / EXECUTE", "The demo invokes the installed project against its checked-in sample log.")
        draw.rounded_rectangle((72, 236, WIDTH - 72, 390), radius=12, fill="#050912", outline="#30415d")
        draw.text((100, 270), "$ afterimage analyze examples/sample.jsonl", font=font(20), fill=TEXT)
        draw.text((100, 316), "--output incident.html --json-summary", font=font(20), fill=TEXT)
        draw.text((100, 430), "INPUT", font=font(16), fill=MUTED)
        draw.text((100, 466), "8 JSONL events · gateway · orders-api · payments-worker", font=font(18), fill=TEXT)

        second, draw = frame("02 / ANALYZE", "Captured stdout from the actual Afterimage CLI process.")
        y = 246
        for line in summary:
            draw.text((100, y), line, font=font(22), fill=TEXT)
            y += 48
        draw.text((100, 450), "HTML report generated successfully", font=font(20), fill=ACCENT)
        draw.text((100, 500), "No network service or external report assets required.", font=font(17), fill=MUTED)

        from afterimage.engine import reconstruct
        from afterimage.parsers import parse_files

        events, parse_errors = parse_files([ROOT / "examples" / "sample.jsonl"])
        incident = reconstruct(events)
        third, draw = frame("03 / RECONSTRUCT", "Event and anomaly values are read from the real analysis result.")
        draw.text((100, 240), f"{len(incident.events):02d} EVENTS", font=font(28), fill=TEXT)
        draw.text((410, 240), f"{len(incident.groups):02d} CORRELATION GROUPS", font=font(28), fill=ACCENT)
        draw.text((930, 240), f"{len(incident.anomalies):02d} ANOMALIES", font=font(28), fill=RED)
        y = 320
        for anomaly in incident.anomalies[:4]:
            color = RED if anomaly.severity == "high" else AMBER
            draw.rounded_rectangle((100, y, WIDTH - 100, y + 58), radius=9, fill="#1b2639")
            draw.text((122, y + 16), anomaly.title[:76], font=font(17), fill=color)
            y += 76
        draw.text((100, 620), f"Parser warnings: {len(parse_errors)} · Report: standalone HTML", font=font(17), fill=MUTED)

        frames = [first, second, third]
        frames[0].save(
            Path(temporary) / "afterimage-cli.gif",
            save_all=True,
            append_images=frames[1:],
            duration=[1800, 1800, 2400],
            loop=0,
            optimize=True,
        )
        destination = Path("/tmp/afterimage-cli.gif")
        destination.write_bytes((Path(temporary) / "afterimage-cli.gif").read_bytes())
        print(f"Created {destination} ({destination.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
