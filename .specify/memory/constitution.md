# CUR Gás Natural Home Assistant Integration Constitution

## Core Principles

### I. Single Network Boundary

All portal network logic MUST live in `api.py`. The coordinator, entities and service
handlers MUST NOT perform HTTP requests. The client MUST own a private cookie jar and
MUST NOT use the shared Home Assistant session. The per-step request headers of the
authorization handshake MUST NOT change without live re-verification, and `/authorize`
MUST run before `/csrf`. Rationale: the authorization server's CORS filter fails the
request that follows a wrong header, so header drift breaks login in ways unit tests
cannot see.

### II. Coordinator Owns State

All entity state MUST live in `coordinator.data`. Entities MUST read
`self.coordinator.data.get(...)` and return `None` for missing values. A statistics
failure MUST NOT fail a poll. Rationale: one normalisation point keeps entities
declarative and keeps a recorder problem from taking the sensors down.

### III. Low-Profile Portal Use

Polling MUST run twice a day (02:00 and 14:00) through `async_track_time_change`; no
periodic loop. Authentication recovery MUST be refresh, then re-login, then fail, once
each. Writes to the portal MUST be user-initiated and MUST send exactly the request the
portal's own front end sends. Rationale: the API is reverse-engineered and unofficial;
the integration must be indistinguishable from normal customer use.

### IV. No Secrets, No Personal Data

Credentials, tokens, and the CUI, NIF or IBAN carried by the contract payload MUST NOT
be committed or logged. Tests and documentation MUST use synthetic placeholders.
Logging MUST go through `_LOGGER`; `print()` is forbidden (ruff `T20`).

### V. Tests Are Mandatory

Every new sensor, endpoint, service action or normalisation change MUST ship with
tests. `tests/test_init.py` (real Home Assistant boot) and
`tests/test_entity_descriptions.py` MUST keep passing. `ruff check` MUST pass; `mypy`
is advisory. Test dependencies MUST stay pinned in `requirements-test.txt` and
`requirements-test-min.txt`.

## Additional Constraints

- Supported floor: Home Assistant 2024.3.3 on Python 3.11; primary target Home
  Assistant 2025.1.4 on Python 3.12.
- No runtime dependencies beyond Home Assistant itself (`manifest.json` requirements
  stay empty unless a change justifies otherwise).
- User-facing strings MUST exist in `strings.json`, `translations/en.json` and
  `translations/pt.json`.
- Behaviour of the reverse-engineered API MUST be documented in
  `custom_components/curgasnatural/docs/API.md`, stating what is verified live and what
  is not.

## Development Workflow

- Conventional commits; no AI attribution; commits only when requested.
- Feature work happens on a feature branch, never on `main`.
- A release bumps `manifest.json`, adds a `CHANGELOG.md` entry and tags `vX.Y.Z`
  matching the manifest version.
- Before a change is reported done: `ruff check`, `ruff format --check`, and
  `pytest tests/ -q` pass.

## Governance

This constitution supersedes other practices where they conflict. `CLAUDE.md` is the
runtime development guidance and MUST stay consistent with it. Amendments are made by
editing this file with a semantic version bump (MAJOR: principle removal or
redefinition; MINOR: new principle or section; PATCH: clarification) and updating
`CLAUDE.md` in the same change. Every plan MUST include a Constitution Check against
the principles above.

**Version**: 1.0.0 | **Ratified**: 2026-12-04 | **Last Amended**: 2026-12-04
