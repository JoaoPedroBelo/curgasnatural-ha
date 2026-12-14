# Contract: `curgasnatural.submit_reading`

```yaml
action: curgasnatural.submit_reading
data:
  value: 325                 # required, whole m³, >= 0
  config_entry_id: <id>      # optional when exactly one entry is loaded
```

- Returns nothing on success; the integration refreshes afterwards.
- Fails with `ServiceValidationError` for input the integration can judge itself and
  with `HomeAssistantError` for anything the portal or the network decides (see
  [data-model.md](../data-model.md)).
- Registered for the domain at integration setup, independent of loaded entries.
