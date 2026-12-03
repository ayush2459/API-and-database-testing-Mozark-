# Execution results — real-time API + database demo

**Result: PASS** — direct execution of the demo and its regression tests.

## Observed workflow

| Elapsed time (ms) | Step | Observation |
|---:|---|---|
| 15 | `POST /orders` | HTTP 201; status = `pending` |
| 17 | `GET /orders/{id}` | HTTP 200; status = `pending` |
| 375 | `GET /orders/{id}` | HTTP 200; status = `processing` |
| 730 | `GET /orders/{id}` | HTTP 200; status = `shipped` |
| 731 | SQLite shipment query | Exactly one matching row |

Timings are observations from one run in the execution environment, not benchmarks or performance guarantees.

## Regression tests

```text
test_api_status_and_database_row_converge ... ok
test_unknown_order_returns_404 ... ok

Ran 2 tests
OK
```

## What the PASS proves

- The create-order API responds with `pending`.
- The API state advances to `processing` and then `shipped`.
- The persisted database state independently reaches exactly one shipment row for that order.
- The test fails if the API does not converge or the shipment row is missing/duplicated.
- Unknown order IDs return HTTP 404.

## What it does not prove

This is a standalone standard-library proof of concept. It does not run inside the Optics Framework runner, does not implement Optics keywords or its project-file syntax, and does not validate the framework's report integration or production security model. GitHub Actions was configured on the demo branch, but no Actions run was available to verify at the time this report was written; the PASS above is from direct execution.
