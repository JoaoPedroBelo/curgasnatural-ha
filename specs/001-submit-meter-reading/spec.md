# Feature Specification: Submit Meter Reading

**Feature Branch**: `001-submit-meter-reading`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Submit a gas meter reading to the CUR Gás Natural portal from Home Assistant, in the same way the Goldenergy integration offers it."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit a reading from Home Assistant (Priority: P1)

A customer reads the gas meter and sends the index to the supplier from Home
Assistant (a dashboard button, the actions tool or an automation) instead of opening
the customer portal.

**Why this priority**: It is the feature. Without it nothing else here has value.

**Independent Test**: With one configured contract, invoke the action with a valid
index and confirm the portal receives one submission for that contract and the
integration refreshes its data.

**Acceptance Scenarios**:

1. **Given** one configured contract whose last registered index is 320, **When** the
   user submits 325, **Then** exactly one submission carrying 325 for that contract's
   delivery point is sent and the integration's data is refreshed afterwards.
2. **Given** one configured contract, **When** the user submits without naming the
   contract, **Then** the only configured contract is used.
3. **Given** two configured contracts, **When** the user submits and names one of
   them, **Then** the submission is made for the named contract only.

---

### User Story 2 - Obvious mistakes never leave Home Assistant (Priority: P2)

A customer who types a wrong value gets an immediate, translated explanation, and
nothing is sent to the supplier.

**Why this priority**: A submitted reading cannot be withdrawn from Home Assistant; a
wrong one affects billing.

**Independent Test**: Invoke the action with a value below the last registered index
and confirm an error is shown and no submission is sent.

**Acceptance Scenarios**:

1. **Given** a last registered index of 320, **When** the user submits 319, **Then**
   the action fails with a message naming both values and nothing is sent.
2. **Given** a last registered index of 320, **When** the user submits 320, **Then**
   the submission is sent (the portal's own form accepts an equal value).
3. **Given** a negative or non-integer value, **When** the user submits it, **Then**
   the action is refused before anything is sent.
4. **Given** two configured contracts, **When** the user submits without naming one,
   **Then** the action fails asking which contract to use.
5. **Given** a named contract that is not loaded, **When** the user submits, **Then**
   the action fails saying so.

---

### User Story 3 - The supplier's refusal is shown as given (Priority: P3)

When the supplier refuses a reading, the customer sees the supplier's own reason.

**Why this priority**: The supplier applies rules the integration cannot know in
advance (reading window, plausibility); its message is the only actionable
information.

**Independent Test**: Simulate a refusal from the supplier and confirm the action
fails with the supplier's message.

**Acceptance Scenarios**:

1. **Given** the supplier refuses the reading with a description, **When** the user
   submits, **Then** the action fails and the message contains that description.
2. **Given** the supplier cannot be reached, **When** the user submits, **Then** the
   action fails with a message saying the reading was not submitted and why.
3. **Given** the stored session has expired, **When** the user submits, **Then** the
   integration signs in again once and the submission still goes through.

---

### Edge Cases

- The integration has not yet learned the contract's delivery point or last index
  (first poll returned no readings): a missing delivery point refuses the action; a
  missing last index skips the local comparison and leaves the decision to the
  supplier.
- The submission succeeds but the follow-up refresh fails: the action still reports
  success, because the reading was accepted.
- The submission is sent outside the supplier's reading window: the supplier decides;
  its answer is surfaced as in User Story 3.
- No contract is configured or loaded: the action exists and fails with a clear
  message.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The integration MUST offer one action that submits a gas meter index,
  as a whole number of m³, for a configured contract.
- **FR-002**: The action MUST accept an optional contract selector; it MUST default
  to the only loaded contract and MUST fail when several are loaded and none is
  named, when the named one is not loaded, or when none is loaded.
- **FR-003**: The action MUST refuse, before contacting the supplier, a value lower
  than the last index the supplier has registered, and MUST accept an equal value.
- **FR-004**: The action MUST refuse negative and non-integer values before
  contacting the supplier.
- **FR-005**: The submission MUST carry the same information the supplier's own web
  form sends: the contract, its delivery point, the energy type and the index.
- **FR-006**: When the supplier refuses the reading, the action MUST fail and show
  the supplier's own description; when no description is given it MUST say so.
- **FR-007**: When the supplier cannot be reached or answers with an error, the
  action MUST fail with a message stating the reading was not submitted.
- **FR-008**: A submission MUST be sent at most once per action call, except for one
  retry after the supplier rejects the session as unauthenticated.
- **FR-009**: After an accepted submission the integration MUST refresh its data so
  the sensors and statistics reflect the new reading; a failed refresh MUST NOT turn
  the accepted submission into an error.
- **FR-010**: All action names, field descriptions and error messages MUST be
  available in English and Portuguese.
- **FR-011**: The action MUST exist whenever the integration is installed, including
  while no contract is loaded.
- **FR-012**: The delivery point, contract identifiers and credentials MUST NOT be
  written to the log.
- **FR-013**: The user documentation MUST describe the action, a dashboard button
  example and an automation example, and the API notes MUST record the submission
  request and which parts are verified against the live supplier.

### Key Entities

- **Meter reading submission**: a whole-number meter index in m³ for one contract's
  delivery point, dated by the supplier at the moment it is received.
- **Contract**: the configured delivery point the reading belongs to, with the last
  index the supplier has registered.
- **Refusal**: the supplier's negative answer, with its status and description.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer can submit a reading from Home Assistant in one action call
  with one required field.
- **SC-002**: 100% of values below the last registered index are stopped before any
  request reaches the supplier.
- **SC-003**: 100% of supplier refusals that carry a description show that
  description to the customer.
- **SC-004**: After an accepted submission, the integration's data is refreshed
  without waiting for the next scheduled poll.
- **SC-005**: Every user-facing string of the action is present in both supported
  languages.

## Assumptions

- Only gas is supplied under this portal, so the action has no energy selector and a
  single-register value.
- The supplier's web form sends no reading date, so the action offers none; the
  reading is dated when received.
- The supplier's form does not use the `minimumValue`/`maximumValue` hints returned
  with the last reading, so the integration does not enforce them either; the
  supplier remains the authority on plausibility and on the reading window.
- The submission request and its refusal shape are taken from the supplier's
  published front-end code. The success answer and the behaviour outside the reading
  window have not been observed live; the first real submission validates them.
- Automated tests never contact the supplier.
