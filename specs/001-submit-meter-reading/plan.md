# Implementation Plan: Submit Meter Reading

**Branch**: `001-submit-meter-reading` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-submit-meter-reading/spec.md`

## Summary

Add a `curgasnatural.submit_reading` service action that sends a gas meter index to
the CUR portal through the same OCC endpoint the portal's front end uses
(`POST /users/current/selfcare/sendMeterRead`). The request lives in `api.py`, the
pre-checks and error translation in the coordinator, and the action registration in
a new `services.py`, mirroring the Goldenergy integration's structure.

## Technical Context

**Language/Version**: Python 3.12 (floor 3.11)

**Primary Dependencies**: Home Assistant 2025.1.4 (floor 2024.3.3), aiohttp (bundled with Home Assistant), voluptuous (bundled)

**Storage**: N/A

**Testing**: pytest with pytest-homeassistant-custom-component and aioresponses

**Target Platform**: Home Assistant custom integration (HACS)

**Project Type**: Home Assistant custom component

**Performance Goals**: One portal request per action call, plus the regular refresh

**Constraints**: No new runtime dependencies; request shape identical to the portal front end; no personal identifiers in logs or fixtures

**Scale/Scope**: One service action, one client method, one coordinator method, translations in 2 languages

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Note |
|-----------|--------|------|
| I. Single Network Boundary | Pass | The request is a new `CurGasNaturalClient` method; `services.py` and the coordinator make no HTTP calls. Login headers are untouched. |
| II. Coordinator Owns State | Pass | Pre-checks read `coordinator.data`; no new state outside it. |
| III. Low-Profile Portal Use | Pass | User-initiated write, sent once, body identical to the front end's. The follow-up refresh is one extra poll per submission. |
| IV. No Secrets, No Personal Data | Pass | The success log line names no identifier; fixtures reuse the synthetic placeholders. |
| V. Tests Are Mandatory | Pass | API, coordinator and real-Home-Assistant tests are part of the tasks. |

Post-design re-check: no change; no violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-submit-meter-reading/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── service-action.md
│   └── portal-send-meter-read.md
└── tasks.md
```

### Source Code (repository root)

```text
custom_components/curgasnatural/
├── __init__.py          # async_setup registers the action; CONFIG_SCHEMA
├── api.py               # async_submit_reading, CurGasNaturalReadingRejected, response error
├── const.py             # EP_SEND_METER_READ
├── coordinator.py       # async_submit_reading: pre-checks, error translation, refresh
├── services.py          # NEW: action schema, entry resolution
├── services.yaml        # NEW: action UI description
├── strings.json         # services + exceptions
├── translations/en.json
├── translations/pt.json
├── manifest.json        # version 0.3.0
└── docs/API.md, docs/ARCHITECTURE.md

tests/
├── test_api.py          # request body, refusal shapes, 401 retry
├── test_coordinator.py  # pre-checks, error translation, refresh
└── test_init.py         # action registered, entry resolution, end to end

README.md, info.md, CHANGELOG.md, CLAUDE.md
```

**Structure Decision**: Existing single-component layout; one new module
(`services.py`) plus its `services.yaml`, as in the Goldenergy integration.
