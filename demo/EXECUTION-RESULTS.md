# Execution results — API + database validation workspace

This file separates completed evidence from the new combined proof awaiting its own CI execution.

## 1. Standalone demo — previously verified

The standalone order-processing proof observed the following state progression in one local run:

| Elapsed time (ms) | Step | Observation |
|---:|---|---|
| 15 | POST /orders | HTTP 201; status = pending |
| 17 | GET /orders/{id} | HTTP 200; status = pending |
| 375 | GET /orders/{id} | HTTP 200; status = processing |
| 730 | GET /orders/{id} | HTTP 200; status = shipped |
| 731 | SQLite shipment query | Exactly one matching row |

These are observations from one run, not benchmarks or performance guarantees.

Standalone regression tests previously passed:

~~~text
test_api_status_and_database_row_converge ... ok
test_unknown_order_returns_404 ... ok

Ran 2 tests
OK
~~~

## 2. Optics API-runner integration — previously verified

[GitHub Actions run #47039784669](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47039784669) completed successfully.

Observed in that run:
- standalone demo: PASS;
- standalone regression tests: 2 passed;
- Optics project-runner integration: 1 passed;
- Optics JUnit report generated;
- combined JSON evidence artifact uploaded.

The integration called Optics run_project and executed Invoke API plus Assert API. The test harness then queried SQLite and checked for exactly one shipment row.

**Important boundary:** the SQLite assertion in this baseline was performed by the pytest harness, not by Optics Assert Query. This run does not prove a unified in-runner API/database workflow.

## 3. Combined Optics API + database proof — pending its own CI result

The new proof branch adds:
- a temporary CI-only combination of the pinned API data-step prototype and database implementation;
- one positive control with Invoke API, Assert Query and Assert API in the same project;
- one negative control where the API read model reports shipped but the shipment row is intentionally absent;
- checks for the generated JUnit report and db_queries.json;
- a fixture-token scan over Optics output files;
- a machine-readable evidence manifest with source revisions and observed outcomes.

**Status: not yet verified.** Do not mark the combined proof as passing until the new GitHub Actions workflow completes and the uploaded artifact has been inspected.

Expected artifact name: centralized-api-database-validation-evidence.

The acceptance checklist is in [../docs/evidence-ledger.md](../docs/evidence-ledger.md).
