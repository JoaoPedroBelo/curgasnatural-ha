# Tasks: Submit Meter Reading

**Input**: Design documents from `/specs/001-submit-meter-reading/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included. The constitution (principle V) makes tests mandatory for a new endpoint and service action.

**Organization**: Tasks are grouped by user story.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Confirm the baseline passes: `.venv/bin/ruff check custom_components/ tests/ scripts/` and `.venv/bin/pytest tests/ -q`

---

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T002 Add `EP_SEND_METER_READ` to `custom_components/curgasnatural/const.py`
- [X] T003 Make `_occ_request` in `custom_components/curgasnatural/api.py` raise a `CurGasNaturalResponseError` (status + body) for HTTP >= 400, keeping `CurGasNaturalError` as its base

---

## Phase 3: User Story 1 - Submit a reading from Home Assistant (Priority: P1) 🎯 MVP

**Goal**: One action call sends the index for the right contract and refreshes the data.

**Independent Test**: Call `curgasnatural.submit_reading` with a valid value in a real Home Assistant test instance and assert the client received it.

### Tests for User Story 1

- [X] T004 [P] [US1] Test the request body and URL of `async_submit_reading` (fields per data-model.md "Portal request") in `tests/test_api.py`
- [X] T005 [P] [US1] Test that the coordinator sends contract id, delivery point and value, then refreshes, in `tests/test_coordinator.py`
- [X] T006 [P] [US1] Test that the action is registered, reaches the client, defaults to the only entry and honours `config_entry_id` with two entries, in `tests/test_init.py`

### Implementation for User Story 1

- [X] T007 [US1] Implement `CurGasNaturalClient.async_submit_reading` in `custom_components/curgasnatural/api.py`
- [X] T008 [US1] Implement `CurGasNaturalCoordinator.async_submit_reading` (send, log without identifiers, refresh) in `custom_components/curgasnatural/coordinator.py`
- [X] T009 [US1] Create `custom_components/curgasnatural/services.py` (schema per data-model.md "Action input", entry resolution) and `custom_components/curgasnatural/services.yaml`
- [X] T010 [US1] Register the action in `async_setup` and add `CONFIG_SCHEMA` in `custom_components/curgasnatural/__init__.py`

---

## Phase 4: User Story 2 - Obvious mistakes never leave Home Assistant (Priority: P2)

**Goal**: Invalid input is refused locally with a translated message.

**Independent Test**: Submit a value below the last index and assert an error and no client call.

### Tests for User Story 2

- [X] T011 [P] [US2] Test below-last refusal, equal-value acceptance, unknown delivery point and unknown last index in `tests/test_coordinator.py`
- [X] T012 [P] [US2] Test negative and non-integer values, unknown entry, several entries without a selector and no loaded entry in `tests/test_init.py`

### Implementation for User Story 2

- [X] T013 [US2] Add the pre-checks (data-model.md "Errors raised to the user": `below_last_reading`, `delivery_point_unknown`) to `custom_components/curgasnatural/coordinator.py`
- [X] T014 [US2] Add the entry-resolution errors (`entry_not_loaded`, `entry_required`, `no_entry_loaded`) to `custom_components/curgasnatural/services.py`

---

## Phase 5: User Story 3 - The supplier's refusal is shown as given (Priority: P3)

**Goal**: Portal refusals and failures surface with the right message.

**Independent Test**: Mock a refusal body and assert the description reaches the raised error.

### Tests for User Story 3

- [X] T015 [P] [US3] Test refusal in a 2xx body (`"400"`), refusal in a 4xx body (`"Error"`), a refusal without description, a plain HTTP error, and the single re-login retry on 401, in `tests/test_api.py`
- [X] T016 [P] [US3] Test translation of `CurGasNaturalReadingRejected` to `reading_rejected`, of other client errors to `submit_failed`, and that a failed refresh after an accepted submission does not raise, in `tests/test_coordinator.py`

### Implementation for User Story 3

- [X] T017 [US3] Add `CurGasNaturalReadingRejected` and refusal detection (data-model.md "Portal refusal") to `custom_components/curgasnatural/api.py`
- [X] T018 [US3] Translate client errors to `HomeAssistantError` in `custom_components/curgasnatural/coordinator.py`

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T019 [P] Add `services` and `exceptions` strings to `custom_components/curgasnatural/strings.json`, `translations/en.json` and `translations/pt.json`, with a test in `tests/test_init.py` that every raised translation key exists in all three files
- [X] T020 [P] Document `sendMeterRead` (request, refusal, unverified items) in `custom_components/curgasnatural/docs/API.md` and the write path in `docs/ARCHITECTURE.md`
- [X] T021 [P] Document the action, a dashboard button and an automation in `README.md`; update `info.md` and `CLAUDE.md`
- [X] T022 Bump `custom_components/curgasnatural/manifest.json` to 0.3.0 and add the `CHANGELOG.md` entry
- [X] T023 Run the quickstart's automated section (ruff check, ruff format --check, pytest) and exercise the action in a real Home Assistant test instance

---

## Dependencies & Execution Order

- Phase 2 blocks all stories. US1 (T007-T010) blocks US2 and US3, which extend the same methods.
- Within a story, tests are written first and must fail before the implementation.
- T019-T021 touch different files and can run in parallel after US3.

## Parallel Example: User Story 1

```text
T004 tests/test_api.py | T005 tests/test_coordinator.py | T006 tests/test_init.py
```

## Implementation Strategy

MVP is User Story 1. US2 and US3 add the safety checks and error surfacing that make
the action fit for real use; all three ship together in 0.3.0.
