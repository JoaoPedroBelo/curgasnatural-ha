# Data Model: Submit Meter Reading

No persistent data is added.

## Action input

| Field | Type | Rules |
|-------|------|-------|
| `value` | integer | required; `>= 0`; not below `coordinator.data["meter_index"]` when that is known |
| `config_entry_id` | string | optional; must name a loaded entry; required when more than one entry is loaded |

## Portal request (`sendMeterRead`)

| Field | Source |
|-------|--------|
| `contractId` | config entry `contract_id` (the contract `guid`) |
| `deliveryPoint` | `coordinator.data["delivery_point"]`, falling back to the entry's `cui` |
| `energyType` | constant `GAS` |
| `gv` | `str(value)` |
| `vazio`, `ponta`, `cheia`, `simples`, `foraVazio` | empty strings |

## Portal refusal

| Field | Meaning |
|-------|---------|
| `submittedStatus` | `"400"` or `"Error"` marks a refusal |
| `submittedDescription` | the portal's reason, shown to the user |

## Errors raised to the user

| Translation key | Raised when | Exception |
|-----------------|-------------|-----------|
| `below_last_reading` | value below the last registered index | `ServiceValidationError` |
| `delivery_point_unknown` | no delivery point known yet | `ServiceValidationError` |
| `entry_not_loaded` / `entry_required` / `no_entry_loaded` | entry resolution fails | `ServiceValidationError` |
| `reading_rejected` | the portal refuses | `HomeAssistantError` |
| `submit_failed` | connection, authentication or other portal error | `HomeAssistantError` |
