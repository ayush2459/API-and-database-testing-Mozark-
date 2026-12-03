# Evidence Ledger

This ledger separates evidence already observed from evidence that the new combined workflow is intended to generate. It must be updated only from actual GitHub Actions artifacts and logs.

## A. Previously verified baseline

| Evidence | Observed result | What it proves | What it does not prove |
|---|---|---|---|
| [GitHub Actions run #47039784669](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47039784669) | Completed successfully | Standalone demo, two regression tests, and one Optics project-runner integration test passed in that run | Does not combine Optics Assert API and Assert Query in one runner |
| [Run artifact #15687067530](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47039784669/artifacts/15687067530) | Uploaded | Machine-readable evidence from the API-runner integration baseline is available | SQLite verification in that baseline was performed by the test harness |
| [Personal workspace PR #3](https://github.com/ayush2459/API-and-database-testing-Mozark-/pull/3) | Open draft | Documents the earlier standalone and API-runner work | Not an upstream Optics PR and not a merged feature |

### Exact baseline limitation

In the earlier integration, Optics executed Invoke API and Assert API through run_project. The SQLite shipment assertion was executed by the surrounding pytest harness. It is not valid to describe that baseline as an Optics Assert Query integration.

## B. Combined proof source revisions

The new workflow pins the exact source commits rather than following moving branch names:

| Source | Repository / ref | Pinned revision |
|---|---|---|
| API data-step prototype | Margesh06/optics-framework — prototype/data-steps | 033b3c559d3fb114ed3fcaff818279aa63825ec1 |
| Database implementation | 21prnv/optics-framework — feat/db-testing | ccf56930fc31c6581f59f77d2b09a4ad19cda2e7 |
| Maintainer's design discussion | [mozarkai/optics-framework#1150](https://github.com/mozarkai/optics-framework/issues/1150) | Live issue; consult current discussion before sharing |

The CI job clones both sources into a temporary directory. It does not push commits, create branches, or modify either upstream repository.

## C. Verified combined execution

[GitHub Actions run #47043304213](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47043304213) completed successfully with 16 tests passed.

[Raw evidence artifact #15688923908](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47043304213/artifacts/15688923908) contains JUnit, db_queries.json, API logs/HAR, internal logs, positive/negative evidence manifests, source revisions, merge-base and conflict-resolution provenance.

Observed positive control:
- One API create request.
- Assert Query passed twice: order status shipped (5 attempts) and shipment count 1 (1 attempt).
- Assert API passed after pending responses.
- Final database state: order shipped, one shipment row.
- Fixture token absent from Optics output files.

Observed negative control:
- API Assert API passed and observed shipped.
- Shipment row was intentionally omitted.
- Assert Query failed with E1003 because it expected 1 and observed 0.
- JUnit records Assert API PASS and Assert Query FAIL.
- Fixture token absent from Optics output files.

Pinned source revisions:
- API prototype: 033b3c559d3fb114ed3fcaff818279aa63825ec1
- Database implementation: ccf56930fc31c6581f59f77d2b09a4ad19cda2e7
- Merge base: f4522a531d4e16c09b7ef75888b5449ab5e66559
- Temporary combined commit: ecb68e959173d470f9b554032a741c98dd7eaba6
- Artifact SHA-256: b1d13479e77d94ebfbdbf81e27a60e2f4a54d17695e4c90a4515cb2d5f127217

The temporary bridge preserves the API prototype's error model and shared build_keywords path, and ports the database error codes, OpticsBuilder factory/lifecycle, Session config/cleanup, Config field/registration and project-runner keyword registration. It does not modify upstream repositories.

## D. Captured combined-run evidence

The workflow uploads an artifact named **centralized-api-database-validation-evidence**. The verified artifact from run #47043304213 contains:

| File | Purpose |
|---|---|
| source-revisions.json | Exact source SHAs, merge base, and temporary combined revision |
| merge-base.txt | Common ancestor used for the integration attempt |
| combined-source-history.txt | Temporary combined source history |
| combined-diff-stat.txt | Database integration delta relative to the pinned API prototype |
| resolved-conflicts.txt | Conflicts encountered and the approved file-level resolution set |
| positive/evidence.json | Machine-readable positive-control outcome |
| positive/junit_output.xml | Optics project-run JUnit report |
| positive/db_queries.json | Database keyword attempts and verdicts |
| negative-control/evidence.json | Machine-readable negative-control outcome |
| negative-control/junit_output.xml | JUnit evidence for expected project failure |
| negative-control/db_queries.json | Database mismatch evidence |

The workflow may also retain API logs and HAR output if present. The test scans those Optics output files for the fixture token before reporting success.

## E. Acceptance criteria

Do not call the combined proof successful unless all of the following are true in the same CI run:

- [x] The two pinned source revisions are recorded.
- [x] The temporary integration build completes with only the reviewed conflicts resolved by the compatibility bridge.
- [x] The conflict manifest and temporary merge commit are present.
- [x] The database unit test and API prototype integration tests pass.
- [x] The positive control passes through one Optics run_project execution.
- [x] The positive control produces two passing Assert Query entries.
- [x] The positive control produces a passing Assert API step.
- [x] The positive control confirms one API create request and exactly one shipment row.
- [x] The negative control reaches the shipped API state but has no shipment row.
- [x] The negative control fails specifically on the database assertion.
- [x] JUnit and db_queries.json are generated for both controls.
- [x] The fixture token is absent from Optics output files.
- [x] The raw artifact can be downloaded and inspected.

## F. Reporting discipline

- A configured workflow is not a test result.
- A test result without its source revisions is incomplete evidence.
- A harness-level database query is not an Optics Assert Query result.
- A positive test without a negative control does not demonstrate that the database assertion catches a missing write.
- A green CI run does not certify production security, server entry points, or released-package support.
- If the merge bridge needs changes, record them as compatibility work and do not present the temporary merge as an upstream-approved implementation.


## G. SQLite read-only regression update (2026-12-03)

[Latest GitHub Actions run #47051659296](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47051659296) completed successfully on PR head `66f95803a1b5e98328c250ca6c2a84da2dd69d1d).

[Raw evidence artifact #15693545135](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47051659296/artifacts/15693545135) was uploaded successfully. Artifact SHA-256: `a88ccdc983bef4f1e5f7cf64613cf83878f3f3c225422cd662f6bb0b5db4b679`.

Observed:
- 21 pytest cases passed.
- The existing database unit tests and maintainer API/database integration tests passed.
- The combined positive and negative order-processing controls passed.
- Five additional SQLite guard cases passed: four write/DDL attempts (`DELETE`, `DROP TABLE`, `CREATE TABLE`, `ALTER TABLE`) each raised `E1002` and left the original table/data unchanged; a normal `SELECT` still returned the expected row.
- The temporary preparation script applied `PRAGMA query_only = ON` to each SQLite connection before executing the user statement.
- One non-fatal pytest configuration warning remains: `asyncio_mode` is not recognized by the installed pytest configuration.

**Important boundary:** the SQLite guard is patched only in the personal proof's temporary CI checkout. No source file in either upstream Optics repository or branch was modified. The result validates the proposed SQLite safeguard and regression behavior; it does not mean PR #752 itself has been fixed or merged upstream.

The maintainer's separate prototype merge commit [8d09d0b](https://github.com/Margesh06/optics-framework/commit/8d09d0b5d4b68f79cb26f12ed37d8e2a5030eceb) includes the discussed rebase architecture changes: database error entries in the `_SPECS` registry, conditional registration through `build_keywords`, and layer assignments for the report/driver modules. This is a maintainer-owned prototype commit, not a commit from this personal proof branch.
