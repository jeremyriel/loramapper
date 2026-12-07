# Security policy

## Design

- LoRaMapper is a **local, single-user** app. By default it binds to `127.0.0.1` and has **no
  authentication**. Do not expose it to a network (`LORAMAPPER_HOST=0.0.0.0`) unless you put it
  behind your own access control.
- Data is stored in a local SQLite file. No telemetry is collected.
- Outbound requests go only to the public map, imagery and terrain tile servers listed in
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Supported versions

Only the latest release gets security fixes.

## Reporting a vulnerability

Please **don't open a public issue** for security problems. Use GitHub's
[private vulnerability reporting](https://github.com/jeremyriel/loramapper/security/advisories/new)
(Security tab → "Report a vulnerability"). Include steps to reproduce and the impact. You'll get an
acknowledgement as soon as practical.
