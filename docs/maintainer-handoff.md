# Maintainer Handoff — Combined API + Database Runner Validation

> Prepared for discussion in [mozarkai/optics-framework#1150](https://github.com/mozarkai/optics-framework/issues/1150). This is a contribution note and reproducibility report, not a claim that the centralized data-step design originated in this repository.

## Why we are sharing this

The existing #1150 discussion already defines the broader direction for API and database data steps. The database implementation is also under review in [PR #752](https://github.com/mozarkai/optics-framework/pull/752).

Our contribution is narrower: we built a reproducible experiment showing that the API and database prototypes can be exercised together through one local CSV/YAML run_project execution, with a positive control, a negative control, and inspectable reports.

The concrete question is whether this combined runner-level regression fixture would be useful to maintainers as the two implementations converge, and whether it should be contributed as a separate/stacked test once the intended integration branch is agreed.

## What was executed

The CI job reconstructs two pinned source revisions in a temporary directory:

| Input | Repository / ref | Commit |
|---|---|---|
| API data-step prototype | Margesh06/optics-framework — prototype/data-steps | 033b3c559d3fb114ed3fcaff818279aa63825ec1 |
| Database implementation | 21prnv/optics-framework — feat/db-testing | ccf56930fc31c6581f59f77d2b09a4ad19cda2e7 |

The two branches do not merge cleanly. The experiment preserves the API prototype's newer runner/error architecture and ports the database error codes, database builder/configuration lifecycle, session cleanup, and project-runner keyword registration. This bridge exists only in the temporary CI checkout. It is not an upstream merge commit, and nothing is pushed to either upstream repository.

## Results

**Latest GitHub Actions run:** [#47051659296](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47051659296)

**Latest raw artifact:** [centralized-api-database-validation-evidence #15693545135](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47051659296/artifacts/15693545135)

The latest CI job completed successfully with 21 passing test cases. In addition to the combined positive/negative order scenario and the upstream-pinned API/database tests, five new SQLite regression cases passed: DELETE, DROP TABLE, CREATE TABLE and ALTER TABLE are rejected with E1002 without changing the original table/data, while SELECT remains functional. The preparation script applies `PRAGMA query_only = ON` to SQLite connections before executing the query. This is a CI-only patch against the temporary checkout, not an upstream Optics commit. One non-fatal warning remains: asyncio_mode is not recognized by the pytest installation used for this targeted run.

### Positive control

One Optics run_project execution ran the ordered sequence:

1. Invoke API — create the order;
2. Assert Query — wait for the database order status to become shipped;
3. Assert Query — assert exactly one shipment row;
4. Assert API — wait for the API read model to report shipped.

Observed in the raw evidence:
- one API create request;
- final database order status shipped;
- exactly one shipment row;
- first database assertion passed after 5 polling attempts;
- shipment-count assertion passed on its first attempt;
- JUnit records Invoke API, both Assert Query steps, and Assert API as passing;
- fixture token absent from captured Optics output files.

### Negative control

The fixture intentionally omits the shipment insert but allows the API read model to reach shipped.

Observed in the raw evidence:
- Assert API passes;
- database shipment count is zero;
- Assert Query fails with E1003 because it expected one row and observed zero;
- JUnit records Assert API as PASS and Assert Query as FAIL;
- fixture token absent from captured Optics output files.

This demonstrates the target gap: API success alone does not prove that the required database write occurred.

## Files to inspect

The downloadable CI artifact contains:
- positive/evidence.json
- positive/junit_output.xml
- positive/db_queries.json
- positive/api_details.log
- positive/api_details.har
- negative-control/evidence.json
- negative-control/junit_output.xml
- negative-control/db_queries.json
- negative-control/api_details.log
- negative-control/api_details.har
- source-revisions.json
- merge-base.txt
- resolved-conflicts.txt
- combined-diff-stat.txt
- combined-source-history.txt

The evidence manifest is generated from the run; the JUnit and query JSON files are the underlying test reports. The CI run and artifact should be used as the source of truth rather than screenshots or manually transcribed summaries. The artifact SHA-256 is b1d13479e77d94ebfbdbf81e27a60e2f4a54d17695e4c90a4515cb2d5f127217.

## Scope and limitations

- This validates the local CSV/YAML run_project path for the exact pinned commits above.
- It does not validate optics live, MCP, optics serve, the SDK facade, optics generate, or a released Optics package.
- It does not establish that the two upstream branches are ready to merge.
- The temporary compatibility bridge is experimental and is not offered as a ready-to-merge upstream implementation.
- The database implementation needs independent security review before production adoption. In particular, read-only enforcement must be guaranteed before SQL execution; checking a result after execution or relying on rollback is not sufficient for every dialect. Result truncation, secret masking, atomic report writes, and session/report lifecycle also deserve review.
- The targeted pytest run emitted an asyncio_mode configuration warning because that option was not recognized in the installed test environment. The tests still passed; this warning is reported rather than hidden.

## Suggested maintainer question

Would this positive/negative run_project integration fixture be useful as a regression test once the API and database work have a shared integration branch? If yes, which branch should it target, and should the test live alongside the database implementation or in the API data-step test suite?

We are happy to adapt the fixture to the repository's preferred test layout and naming conventions. We have not changed upstream code or opened an upstream PR as part of this experiment.

## Integration and reproduction guide

A maintainer-oriented guide now documents prerequisites, exact local reproduction commands, expected positive/negative outcomes, evidence locations, a staged upstream adoption approach, and the security-readiness checklist: [Maintainer Integration Guide](INTEGRATION-GUIDE.md).

## Related workspace material

- [Workspace README](../README.md)
- [Technical design and diagrams](centralized-validation-design.md)
- [Evidence ledger](evidence-ledger.md)
- [Execution results](../demo/EXECUTION-RESULTS.md)
- [Combined integration test](../demo/test_combined_optics_api_database.py)
- [Preparation script](../scripts/prepare_combined_optics.sh)
