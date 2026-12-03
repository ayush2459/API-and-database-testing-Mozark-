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

## C. Required combined-run evidence

The workflow uploads an artifact named **centralized-api-database-validation-evidence**. The expected contents are:

| File | Purpose |
|---|---|
| source-revisions.json | Exact source SHAs, merge base, and temporary combined revision |
| merge-base.txt | Common ancestor used for the integration attempt |
| combined-source-history.txt | Temporary combined source history |
| combined-diff-stat.txt | Scope of the temporary combined source |
| resolved-conflicts.txt | Conflicts encountered and the approved file-level resolution set |
| positive/evidence.json | Machine-readable positive-control outcome |
| positive/junit_output.xml | Optics project-run JUnit report |
| positive/db_queries.json | Database keyword attempts and verdicts |
| negative-control/evidence.json | Machine-readable negative-control outcome |
| negative-control/junit_output.xml | JUnit evidence for expected project failure |
| negative-control/db_queries.json | Database mismatch evidence |

The workflow may also retain API logs and HAR output if present. The test scans those Optics output files for the fixture token before reporting success.

## D. Acceptance criteria

Do not call the combined proof successful unless all of the following are true in the same CI run:

- [ ] The two pinned source revisions are recorded.
- [ ] The temporary integration build completes with only the reviewed conflicts resolved by the compatibility bridge.
- [ ] The conflict manifest and temporary merge commit are present.
- [ ] The database unit test and API prototype integration tests pass.
- [ ] The positive control passes through one Optics run_project execution.
- [ ] The positive control produces two passing Assert Query entries.
- [ ] The positive control produces a passing Assert API step.
- [ ] The positive control confirms one API create request and exactly one shipment row.
- [ ] The negative control reaches the shipped API state but has no shipment row.
- [ ] The negative control fails specifically on the database assertion.
- [ ] JUnit and db_queries.json are generated for both controls.
- [ ] The fixture token is absent from Optics output files.
- [ ] The raw artifact can be downloaded and inspected.

## E. Reporting discipline

- A configured workflow is not a test result.
- A test result without its source revisions is incomplete evidence.
- A harness-level database query is not an Optics Assert Query result.
- A positive test without a negative control does not demonstrate that the database assertion catches a missing write.
- A green CI run does not certify production security, server entry points, or released-package support.
- If the merge bridge needs changes, record them as compatibility work and do not present the temporary merge as an upstream-approved implementation.
