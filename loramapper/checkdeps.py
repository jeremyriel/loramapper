"""Verify that every pinned package in requirements.txt is installed at the pinned version,
and that the vendored frontend assets are present.

Standard library only, so it can run before anything is installed.
Exit code 0 = all good, 1 = something missing or a version mismatch (details printed).

    python -m loramapper.checkdeps [path/to/requirements.txt]
"""

from __future__ import annotations

import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_PY = (3, 12)

VENDORED = [
    "loramapper/static/vendor/leaflet/leaflet.js",
    "loramapper/static/vendor/leaflet/leaflet.css",
    "loramapper/static/vendor/geoman/leaflet-geoman.js",
    "loramapper/static/vendor/geoman/leaflet-geoman.css",
    "loramapper/static/vendor/fonts/PTSansNarrow-Regular.ttf",
    "loramapper/static/vendor/fonts/PTSansNarrow-Bold.ttf",
    "loramapper/static/vendor/fonts/PTSerif-Italic.ttf",
    "loramapper/static/vendor/fonts/PTSerif-Regular.ttf",
    "loramapper/static/vendor/fonts/Exo2-Regular.ttf",
    "loramapper/static/vendor/fonts/Exo2-SemiBold.ttf",
    "loramapper/static/vendor/fonts/Exo2-ExtraBold.ttf",
    "loramapper/static/brand/favicon.svg",
    "loramapper/static/brand/logo-on-dark.svg",
]

_REQ = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?\s*==\s*([^\s;]+)\s*(?:;\s*(.+))?$")


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _marker_applies(marker: str | None) -> bool:
    if not marker:
        return True
    try:
        from packaging.markers import Marker  # usually available, but optional
        return Marker(marker).evaluate()
    except Exception:
        # Without `packaging`, only the markers this project actually uses are evaluated.
        import platform
        env = {"sys_platform": sys.platform,
               "platform_python_implementation": platform.python_implementation()}
        for key, op, val in re.findall(r"(\w+)\s*(==|!=)\s*'([^']*)'", marker):
            if key not in env:
                return True  # unknown marker: be conservative and require the package
            if (env[key] == val) != (op == "=="):
                return False
        return True


def parse_requirements(path: Path) -> list[tuple[str, str]]:
    reqs = []
    for line in path.read_text().splitlines():
        line = line.split(" #", 1)[0].strip()
        if not line or line.startswith("#"):
            continue
        m = _REQ.match(line)
        if not m:
            raise ValueError(f"Unsupported requirement line (pin with ==): {line!r}")
        name, ver, marker = m.groups()
        if _marker_applies(marker):
            reqs.append((name, ver))
    return reqs


def check(req_path: Path) -> list[str]:
    problems = []
    if sys.version_info < MIN_PY:
        problems.append(f"Python {'.'.join(map(str, MIN_PY))}+ required, found {sys.version.split()[0]}")
    for name, want in parse_requirements(req_path):
        try:
            have = metadata.version(name)
        except metadata.PackageNotFoundError:
            problems.append(f"missing   {name}=={want}")
            continue
        if have != want:
            problems.append(f"version   {name}: installed {have}, required {want}")
    for rel in VENDORED:
        if not (ROOT / rel).is_file():
            problems.append(f"asset     {rel} not found")
    return problems


def main() -> int:
    req = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "requirements.txt"
    problems = check(req)
    if problems:
        print("[LoRaMapper] dependency check FAILED:")
        for p in problems:
            print("   ", p)
        return 1
    print(f"[LoRaMapper] dependency check OK ({len(parse_requirements(req))} packages, Python {sys.version.split()[0]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
