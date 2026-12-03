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


## Optics project-runner integration

The order scenario was also executed through the Optics `run_project` path using the maintainer's `Margesh06/optics-framework@prototype/data-steps` branch.

- GitHub Actions runner-integration job: **1 passed**.
- The generated Optics JUnit report was present.
- The API test created the order once and used `Assert API` to wait for `shipped`.
- The integration harness independently checked SQLite and required one shipment row.
- The test also checked that the demo authorization token did not appear in the generated Optics output files.

Latest successful full CI run (both jobs green): https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47039784669\n\nThe first combined attempt exposed a test-discovery mistake; the workflow was corrected to keep unittest and pytest discovery separate. The corrected full run passed both jobs.

**Important scope note:** the SQLite assertion is still performed by the test harness, not by Optics' `Assert Query` keyword. The #1150 API prototype and the separate #752 database PR are not yet combined in one upstream runner build. This demo therefore proves API runner integration plus persisted-state verification, not a unified in-runner API/database keyword.
