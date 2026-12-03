# Execution results — API + database validation workspace

This file separates completed evidence from the earlier baseline. Results below come from the named GitHub Actions runs and their uploaded artifacts.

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

## 2. Earlier Optics API-runner integration — verified baseline

[GitHub Actions run #47039784669](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47039784669) completed successfully.

Observed in that run:
- standalone demo: PASS;
- standalone regression tests: 2 passed;
- Optics project-runner integration: 1 passed;
- Optics JUnit report generated;
- combined JSON evidence artifact uploaded.

The integration called Optics run_project and executed Invoke API plus Assert API. The test harness then queried SQLite and checked for exactly one shipment row.

**Important boundary:** the SQLite assertion in this baseline was performed by the pytest harness, not by Optics Assert Query. This run does not prove a unified in-runner API/database workflow.

## 3. Combined Optics API + database proof — verified

**PASS** [GitHub Actions run #47043304213](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47043304213)

The run completed successfully. The targeted pytest invocation emitted 16 passing test dots and one non-fatal PytestConfigWarning because asyncio_mode was not recognized by the installed pytest configuration. It reconstructed the two pinned Optics prototype revisions in a temporary CI checkout, installed the combined runner, executed the targeted upstream tests and both combined controls, and uploaded the raw evidence artifact.

[Download the combined evidence artifact from GitHub Actions](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47043304213/artifacts/15688923908)

### Positive control — PASS

One Optics run_project execution contained:
1. Invoke API — created one order;
2. Assert Query — waited for the database order status to become shipped;
3. Assert Query — verified exactly one shipment row;
4. Assert API — waited for the API read model to report shipped.

Observed evidence:
- API create requests: 1;
- API observed pending responses before shipped;
- database order status: shipped;
- shipment rows: 1;
- database assertions: 2 passed, 0 failed;
- database polling attempts: 5 for order status, 1 for shipment count;
- JUnit contains passing Invoke API, both Assert Query steps, and Assert API;
- fixture token absent from captured Optics output files.

### Negative control — expected failure, verified

The fixture intentionally omitted the shipment insert while allowing the API read model to report shipped.

Observed evidence:
- API assertion: PASS;
- database shipment rows: 0;
- database assertion: FAIL, expected 1 and observed 0;
- Optics error code: E1003;
- JUnit explicitly records Assert API as PASS and Assert Query as FAIL;
- fixture token absent from captured Optics output files.

This is the key demonstration: an API-only check would have passed, while the combined workflow detected the missing persisted shipment.

### Source provenance

The combined run used these pinned upstream revisions:

| Source | Revision |
|---|---|
| API data-step prototype | Margesh06/optics-framework@033b3c559d3fb114ed3fcaff818279aa63825ec1 |
| Database implementation | 21prnv/optics-framework@ccf56930fc31c6581f59f77d2b09a4ad19cda2e7 |
| Merge base | f4522a531d4e16c09b7ef75888b5449ab5e66559 |
| Temporary combined validation commit | ecb68e959173d470f9b554032a741c98dd7eaba6 |

The temporary integration preserves the API prototype's newer runner/error architecture and ports the database builder, session lifecycle, config and project-runner keyword registration. The captured integration diff is 15 files, 379 insertions and 6 deletions relative to the API prototype. It is not an upstream merge and does not modify either upstream repository.

## 4. Scope and limitations

The combined proof validates the local CSV/YAML run_project path with the two pinned prototype revisions. It does not establish support in a released Optics package, optics live, MCP, optics serve, the SDK facade, or optics generate.

The database implementation still requires separate security review before production adoption, particularly around read-only enforcement and transaction behavior across supported SQL engines.

The evidence ledger records the exact acceptance criteria and provenance rules in [../docs/evidence-ledger.md](../docs/evidence-ledger.md).
