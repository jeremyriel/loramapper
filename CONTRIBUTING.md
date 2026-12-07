# Contributing to LoRaMapper

Thanks for helping! Bug reports, docs fixes and features are all welcome.

## Ground rules

1. **All map math stays server-side and deterministic.** Every coordinate, distance, bearing, circle,
   line, coverage polygon and profile is computed in Python with `pyproj.Geod` (WGS84), `shapely` in a
   local projection, or the pinned WMM model. The browser only displays results. Don't add haversine,
   spherical shortcuts or `L.circle`.
2. **Test the math.** New geometry needs tests against reference values (see `tests/test_geodesy.py`).
3. **Keep it local.** No telemetry, accounts or required cloud services.
4. **Pinned dependencies.** If you change dependencies, update `pyproject.toml`, `uv.lock` and
   `requirements.txt`. The launchers depend on the last one.
5. **Brand assets are generated.** Change `scripts/brand.py`, then regenerate; don't edit logo files by
   hand.

## Setup

```sh
uv sync
uv run pytest
uv run loramapper --open
```

## Pull requests

- Keep each PR focused, and describe what changed and how you tested it.
- Run `uv run pytest` and `python -m loramapper.checkdeps`.
- For UI changes, include a screenshot. `uv run python scripts/capture.py` regenerates the docs
  screenshots (needs network access and `uv run playwright install chromium` if Chrome isn't
  installed).
- Update the docs (`README.md`, `docs/`) and `CHANGELOG.md` when behaviour changes.

## Reporting bugs

Open an issue with your OS, Python version, browser, steps to reproduce, and what you expected. A
GeoJSON export of a small project that shows the problem helps a lot.

By contributing you agree that your contributions are licensed under the MIT License, and you agree to
follow the [Code of Conduct](CODE_OF_CONDUCT.md).
