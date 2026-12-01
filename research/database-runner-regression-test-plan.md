# Database-only project-runner regression test plan

> **Status:** Preparation only. This plan targets the unmerged [Optics Framework PR #752](https://github.com/mozarkai/optics-framework/pull/752), currently on `21prnv:feat/db-testing`. It is not an upstream change and must be adjusted to the final merged implementation and maintainer guidance.

## Goal

Add a focused regression test that exercises the database keywords through the public in-process project entry point, `run_project`, rather than constructing `Database` directly. The test should protect the user-facing contract: project files are discovered, config is loaded, the database is registered, keywords execute, stored values flow to later steps, and reports are written.

## Why this boundary

The current PR test at `tests/units/api/test_database.py` constructs `Database` with a `SimpleNamespace` and a fake `get_database` callback. It tests useful component behavior, but bypasses the project-runner path.

The upstream `CLAUDE.md` identifies `run_project` as the in-process execution entry point. The existing `tests/units/helpers/test_execute.py` demonstrates a compact project fixture built from `test_cases/test_cases.csv`, `modules/modules.csv`, and `config.yaml`, then calls `run_project(..., use_printer=False)`.

## Proposed test shape

Keep the test self-contained and use only a temporary directory and temporary SQLite database.

1. Create a small SQLite database with a known table and one or more rows.
2. Create the minimum project files using the same CSV conventions as `tests/units/helpers/test_execute.py`.
3. Configure one enabled SQLAlchemy database in `config.yaml`, with its URL supplied through a test environment variable. Do not commit credentials or depend on an external database service.
4. Define a database-only test journey in the project's module/test-case files.
5. Call `run_project(str(tmp_path), use_printer=False)`.
6. Inspect the database query report and JUnit report in the configured execution-output location after the run.

The exact CSV row shape, keyword argument encoding, and report paths must be copied from current upstream conventions and verified against the branch before writing the test. Do not invent a new fixture format.

## Contract assertions

### Successful execution

- A `Run Query` step returns the expected result.
- `store_as` exposes the result to a later keyword step as a project variable.
- A later `Assert Query` step succeeds for a matching value.
- `run_project` reports a successful run.

### Assertion failure

- A deliberately incorrect `Assert Query` produces a failed project result.
- The query report records the failed assertion and expected/actual outcome using the implementation's documented schema.
- The JUnit report records the failed test/keyword outcome.

### Query error and report coverage

- Include a focused error case only if it can be expressed cleanly through the real project runner without making the test brittle.
- Verify query/report counts and statuses from the actual report schema; avoid duplicating implementation details unnecessarily.

### Data integrity

The existing component test attempts a `DELETE`, expects the query to be rejected, and checks that the row remains. Preserve this check only after confirming the current SQLAlchemy implementation and its supported dialect behavior. A post-execution `returns_rows` check or transaction rollback alone is not sufficient proof that every write/DDL operation is prevented. Do not describe the feature as safely read-only unless the implementation enforces that guarantee.

## Existing upstream references inspected

- `CLAUDE.md`: execution journey; identifies `run_project` as the in-process entry point.
- `tests/units/helpers/test_execute.py`: `_make_project` fixture pattern and driver-free `run_project` test.
- `tests/units/api/test_database.py`: current direct-component database test.
- `optics_framework/helper/execute.py`: `run_project` constructs `ExecuteRunner`, executes the project, and returns a pass/fail boolean.
- `optics_framework/common/session_manager.py`: enabled configuration is forwarded into the session's `OpticsBuilder`; database configuration is passed to `add_database`.
- `optics_framework/common/Junit_eventhandler.py`: session-scoped JUnit handler setup and output-path selection.

All references above were inspected on `21prnv/optics-framework`, branch `feat/db-testing`, during preparation on 2026-12-01.

## Acceptance checklist

- [ ] Maintainer confirms whether a stacked PR is welcome or whether to wait for #752 to merge.
- [ ] Re-fetch PR #752 and use its current head commit before implementation.
- [ ] Confirm the exact project CSV/YAML syntax from existing upstream examples.
- [ ] Confirm the database query-report and JUnit output paths/schema.
- [ ] Add the end-to-end runner test without broad production-code changes.
- [ ] Run the focused test and relevant existing database/runner tests.
- [ ] Run the repository's required lint/format checks.
- [ ] Review read-only behavior separately; do not let the test overstate its guarantee.
- [ ] Submit upstream only after the contribution route is clear and the user approves.

## Scope exclusions

This test plan does not attempt to fix all CodeRabbit findings on PR #752, redesign the database API, add support for multiple databases, or address the separate shared-server security work. Those require separate decisions and review.
