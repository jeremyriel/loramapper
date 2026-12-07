"""Environment settings. LORAMAPPER_* names win; the pre-1.0 LORAMAP_* names still work."""

from __future__ import annotations

import os


def env(name: str, default: str | None = None) -> str | None:
    """Return LORAMAPPER_<name>, else legacy LORAMAP_<name>, else default."""
    for prefix in ("LORAMAPPER_", "LORAMAP_"):
        v = os.environ.get(prefix + name)
        if v:
            return v
    return default
