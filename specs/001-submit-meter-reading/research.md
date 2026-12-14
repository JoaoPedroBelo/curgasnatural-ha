# Research: Submit Meter Reading

Source for the portal behaviour: the portal's public front-end bundles
(`main-*.js`, `chunk-*.js` under `https://portal.curgasnatural.pt/curpath/`), read on
2026-12-04. Nothing below was observed on a live submission.

## Endpoint and request body

- **Decision**: `POST /occ/v2/galpcurarea/users/current/selfcare/sendMeterRead` with
  `{"deliveryPoint", "contractId", "energyType": "GAS", "vazio": "", "ponta": "",
  "cheia": "", "simples": "", "foraVazio": "", "gv": "<index>"}`, all values strings.
- **Rationale**: This is the front end's `toSendReadingApi` mapping; its reading card
  fills only `value` (mapped to `gv`) for gas, `deliveryPoint` from
  `getLastMeterRead`, `contractId` from the contract `guid`. The empty register
  fields are sent as empty strings, so they are kept.
- **Alternatives considered**: Omitting the empty registers (rejected: deviates from
  the only known-good request).

## Refusal shape

- **Decision**: Treat a JSON answer whose `submittedStatus` is `"400"` or `"Error"`
  (case-insensitive) as a refusal carrying `submittedDescription`, whether it arrives
  with HTTP 2xx or with an HTTP 4xx error body. Any other 4xx/5xx without that shape
  is a generic failure.
- **Rationale**: The front-end service throws on `submittedStatus === "400"` in a 2xx
  body; the reading card reads `submittedStatus === "Error"` with
  `submittedDescription` from the error object. Both spellings exist in the bundle.
- **Alternatives considered**: Treating any `submittedStatus` other than a known
  success value as a refusal (rejected: the success value is not known).

## Reading date

- **Decision**: No date field.
- **Rationale**: The request body has none; the portal dates the reading on receipt.

## Local validation

- **Decision**: Refuse values below the last registered index; accept equal values;
  do not enforce `minimumValue`/`maximumValue`.
- **Rationale**: The portal form disables submission only when the value is below the
  last reading and never reads the min/max hints.
- **Alternatives considered**: Enforcing min/max locally (rejected: stricter than the
  portal, and their meaning is not verified).

## Reading window

- **Decision**: Do not block submissions outside `idealPeriodBegin..idealPeriodEnd`.
- **Rationale**: Whether the server refuses outside the window is unknown; the server
  is the authority and its message is surfaced.

## Value type

- **Decision**: Whole m³ (`int >= 0`), sent as its decimal string.
- **Rationale**: Every `gv` the portal returns is a whole number; the meter index
  billed is in whole m³.

## Retry on an unauthenticated answer

- **Decision**: Reuse `_occ_request`'s single re-login retry.
- **Rationale**: A 401/403 means the first request was not accepted, so re-sending
  cannot duplicate the reading. Connection errors are not retried.

## Action registration

- **Decision**: Register once in `async_setup` with
  `CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)`; resolve the target
  entry from an optional `config_entry_id`.
- **Rationale**: Home Assistant's guidelines require actions to exist while no entry
  is loaded; same pattern as the Goldenergy integration.

## Open items for live validation

- The success body of `sendMeterRead`.
- The HTTP status that accompanies a refusal.
- Whether the server refuses outside the reading window.
