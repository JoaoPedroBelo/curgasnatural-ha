# Quickstart: validating Submit Meter Reading

## Automated

```bash
.venv/bin/ruff check custom_components/ tests/ scripts/
.venv/bin/ruff format --check custom_components/ tests/ scripts/
.venv/bin/pytest tests/ -q
```

Expected: no lint findings, all tests pass. The tests cover the request body, both
refusal shapes, the single re-login retry, the local pre-checks, entry resolution and
the action running inside a real Home Assistant instance.

## Live (manual, once, with a real meter reading)

1. Install the branch in Home Assistant and reload the integration.
2. In **Developer Tools → Actions**, call `curgasnatural.submit_reading` with a value
   below the current meter index. Expected: refused locally, nothing sent.
3. Call it with the real index read from the meter. Expected: no error, and after the
   refresh the *Last reading date* sensor shows today with origin
   `Leitura do cliente`.
4. Record the observed success body and any refusal status in
   `custom_components/curgasnatural/docs/API.md`.
