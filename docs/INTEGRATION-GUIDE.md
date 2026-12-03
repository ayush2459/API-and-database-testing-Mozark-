# Maintainer Integration Guide — Combined API + Database Validation

This guide explains how to reproduce the isolated proof and how to evaluate it for a future Optics integration. It is **not** a production installation guide and does not claim that the temporary compatibility bridge is ready to merge upstream.

## 1. What this guide covers

The proof exercises one local CSV/YAML `run_project` execution containing:

1. `Invoke API` — create an order through HTTP.
2. `Assert Query` — wait for the database order status to become `shipped`.
3. `Assert Query` — verify exactly one shipment row exists.
4. `Assert API` — wait for the API read model to report `shipped`.

Two controls are included:

- **Positive control:** the shipment row is written; all four steps pass.
- **Negative control:** the API read model still reaches `shipped`, but the shipment insert is omitted; `Assert API` passes and `Assert Query` fails with `E1003` (expected 1 row, observed 0).

## 2. Prerequisites

The verified GitHub Actions workflow uses:

- Linux (Ubuntu runner);
- Python 3.12;
- Git;
- network access to the two public source repositories and Python package index;
- permission to create files under the workspace and the temporary directory.

The fixture uses a loopback-only HTTP server and a temporary SQLite database. It does not require a real external API account, production database, or external credentials. The token in the fixture is a dummy test value.

## 3. Pinned source inputs

The preparation script reconstructs these exact source revisions:

| Input | Repository | Pinned commit |
|---|---|---|
| API data-step prototype | `Margesh06/optics-framework` | `033b3c559d3fb114ed3fcaff818279aa63825ec1` |
| Database implementation | `21prnv/optics-framework` | `ccf56930fc31c6581f59f77d2b09a4ad19cda2e7` |
| Merge base | — | `f4522a531d4e16c09b7ef75888b5449ab5e66559` |

Do not silently replace these pins when reproducing the reported result. A new source revision is a new experiment and should produce a new evidence record.

## 4. Reproduce the combined proof locally

Run these commands from the root of this evidence workspace on Linux or macOS. On Windows, use WSL or a compatible Bash environment.

```bash
# Remember the absolute path to this workspace before changing directories.
WORKSPACE_ROOT="$(pwd)"

# Reconstruct the pinned source revisions and temporary compatibility bridge.
bash scripts/prepare_combined_optics.sh

# The script defaults to /tmp/optics-combined and removes that directory first.
# Do not place unrelated files in that directory.
cd /tmp/optics-combined

python -m pip install --upgrade pip
python -m pip install -e ".[sqlalchemy]"
python -m pip install pytest-cov

# Run the same targeted tests as the CI workflow.
python -m pytest -q \
  tests/units/api/test_database.py \
  tests/integration/test_data_steps.py \
  "$WORKSPACE_ROOT/demo/test_combined_optics_api_database.py" \
  "$WORKSPACE_ROOT/demo/test_sqlite_readonly_guard.py"
```

The command above intentionally mirrors `.github/workflows/centralized-api-db-validation.yml`. The CI workflow is the authoritative reproduction path for the published result. If the workspace is not at the expected location, set `WORKSPACE_ROOT` to its absolute path before running the test command.

### Evidence output

The preparation script writes source provenance and merge details under:

```text
demo/artifacts/combined/
```

The combined test writes per-control reports under:

```text
demo/artifacts/combined/positive/
demo/artifacts/combined/negative-control/
```

Depending on the runner and test result, inspect:

- `evidence.json` — observed API/database state and test summary;
- `junit_output.xml` — keyword-level test results;
- `db_queries.json` — database assertion attempts and outcomes;
- `api_details.log` and `api_details.har` — captured API activity;
- `source-revisions.json`, `merge-base.txt`, `resolved-conflicts.txt`, and `combined-diff-stat.txt` — source provenance and temporary integration details.

The CI workflow uploads the evidence directory even when tests fail, where available. A failed run should be investigated from its raw reports; do not infer success from artifact existence alone.

## 5. Expected results

### Positive control

Expected observations:

- one API create request;
- order status reaches `shipped`;
- exactly one shipment row exists;
- both `Assert Query` keywords pass;
- `Assert API` passes;
- JUnit records all four workflow keywords as passing.

### Negative control

The fixture sets `persist_shipment = False` while still allowing the API read model to reach `shipped`.

Expected observations:

- `Assert API` passes;
- shipment row count is zero;
- `Assert Query` fails with `E1003`;
- JUnit records the API assertion as PASS and the database assertion as FAIL;
- the overall negative-control project execution fails as designed.

The negative control is an expected test failure inside a passing pytest regression test. It must not be mistaken for a failing CI job.

### SQLite read-only regression

The temporary CI checkout applies a narrowly scoped SQLite guard before executing each statement:

```python
if self._engine.dialect.name == "sqlite":
    connection.exec_driver_sql("PRAGMA query_only = ON")
```

This is necessary because Python's SQLite driver can execute DDL outside the transaction rollback behavior relied on by the original engine. The additional regression test attempts `DELETE`, `DROP TABLE`, `CREATE TABLE`, and `ALTER TABLE`; each must raise `E1002` and leave the original table and row unchanged. A normal `SELECT` must still succeed.

**Scope:** this guard is applied only by the personal proof's temporary CI preparation script. It is not yet a commit to the upstream Optics PR or maintainer prototype. The upstream implementation should adopt and test the equivalent guard in its own source before the feature is described as fixed. PostgreSQL can additionally use a read-only transaction; MySQL implicitly commits DDL, so transaction rollback is not a universal safeguard. A read-only database account remains the cross-dialect protection. The SQLite regression here does not certify PostgreSQL or MySQL behavior.

## 6. How to evaluate adoption on an upstream integration branch

The compatibility script is a CI-only experiment. It reconstructs two unmerged snapshots and applies a small, explicit bridge for the tested runner path. It is **not** a ready-to-merge Optics patch.

Once maintainers identify a shared API/database integration branch, a safe adoption sequence would be:

1. **Agree on the target branch and ownership.** Ask maintainers whether the fixture belongs with the API data-step tests, the database tests, or a dedicated integration-test directory.
2. **Start from the agreed upstream branch.** Do not merge the temporary combined commit or copy its generated merge result wholesale.
3. **Inspect the native APIs.** Compare the branch's current keyword registration, configuration schema, builder/factory lifecycle, session teardown, error taxonomy, and report-writing conventions with the bridge described in `scripts/prepare_combined_optics.sh`.
4. **Port only the required fixture and minimal integration changes.** Prefer native upstream abstractions and avoid duplicating database lifecycle or keyword registration.
5. **Keep the two controls.** Preserve the positive case and the negative case in which the API passes but the required database row is absent.
6. **Run the repository's complete relevant test suite.** Include supported Python versions and SQL dialects as directed by maintainers; do not treat this SQLite proof as cross-dialect validation.
7. **Review security and lifecycle behavior before production use.** Resolve the checklist below before describing the integration as production-ready.
8. **Submit a focused upstream PR only after maintainers confirm the target and scope.** Link the source pins, CI run, raw evidence, and any deviations from this experiment.

## 7. Security and production-readiness review

This proof is a local test fixture, not a security certification. Before adopting database assertions in a production-capable runner, review at least:

- **Read-only enforcement:** reject writes and DDL before execution, using a strategy appropriate to each supported SQL dialect. Do not rely only on rollback or checking results after execution.
- **Connection and transaction lifecycle:** define ownership, commit/rollback behavior, cleanup on exceptions, and teardown across repeated project runs.
- **Query-result limits:** bound rows, columns, execution time, and serialized report size.
- **Secret handling:** mask credentials and sensitive query parameters in logs, JUnit, HAR, and JSON reports.
- **Atomic evidence writes:** avoid partially written or inconsistent reports when a run is interrupted.
- **Configuration validation:** reject ambiguous or unsupported database configurations with actionable errors.
- **Dialect coverage:** test the enforcement and query behavior against every database engine the feature intends to support.

## 8. Verified reference evidence

The exact-head combined CI run and artifact linked from the contribution are:

- [Verified GitHub Actions run #47043521827](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47043521827)
- [Raw evidence artifact #15689816101](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47043521827/artifacts/15689816101)
- [Combined regression test](../demo/test_combined_optics_api_database.py)
- [Preparation and compatibility script](../scripts/prepare_combined_optics.sh)
- [Evidence ledger](evidence-ledger.md)
- [Maintainer handoff](maintainer-handoff.md)

The latest targeted CI run, [#47051659296](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47051659296), completed successfully with **21 passing test cases**, including the five SQLite read-only regression cases (four blocked write/DDL statements plus one successful read). Its [raw evidence artifact #15693545135](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47051659296/artifacts/15693545135) is available for inspection. The run also emitted one non-fatal pytest configuration warning because `asyncio_mode` was not recognized by the installed pytest configuration; this is documented rather than hidden.

## 9. Explicit scope boundary

This proof validates only the local CSV/YAML `run_project` path for the pinned source revisions and temporary CI bridge. It does not establish support for `optics live`, MCP, `optics serve`, the SDK facade, `optics generate`, or a released package. It does not prove that the upstream branches are merge-ready, and no upstream Optics repository or branch was modified by this experiment.
