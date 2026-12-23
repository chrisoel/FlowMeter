"""Prüft, dass die SBOM zu den fixierten Laufzeitabhängigkeiten passt."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def canonical(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def test_sbom_matches_requirements():
    sbom = json.loads((ROOT / "sbom.cdx.json").read_text(encoding="utf-8"))
    components = {canonical(c["name"]): c["version"] for c in sbom["components"]}
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    pinned = dict(re.findall(r"^([\w.-]+)==(\S+)$", requirements, flags=re.MULTILINE))

    assert sbom["specVersion"] == "1.7"
    assert {canonical(name): version for name, version in pinned.items()} == components
