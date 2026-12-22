"""Build a portable dashboard. No server, tracking scripts or external libraries."""

import json
from pathlib import Path


def build():
    template = Path("engine/template.html").read_text(encoding="utf8")
    payload = json.loads(Path("reports/results.json").read_text())
    doc = template.replace("__EVIDENCE__", json.dumps(payload, separators=(",", ":")))
    Path("docs/index.html").write_text(doc, encoding="utf8")


if __name__ == "__main__":
    build()
