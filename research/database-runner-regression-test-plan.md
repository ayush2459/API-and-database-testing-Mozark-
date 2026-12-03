# Database + API data-step contribution plan

> **Status:** Preparation only. This plan tracks upstream PR [#752](https://github.com/mozarkai/optics-framework/pull/752) and design issue [#1150](https://github.com/mozarkai/optics-framework/issues/1150). It is not an upstream change. Do not implement against the old PR branch until its base and the design direction are settled.

## Current upstream position (checked 2026-12-03)

- PR #752, `feat(database): check the application's database from a test`, remains **open and unmerged**.
- Its head is `21prnv:feat/db-testing` at `ccf56930fc31c6581f59f77d2b09a4ad19cda2e7`. GitHub currently reports the PR as `mergeable: false` / `mergeable_state: dirty`; treat the branch as needing rebase before any stacked work.
- My question on #752 asking whether to stack a runner-level regression test or wait for merge has no maintainer reply in the discussion fetched on 2026-12-03.
- Issue #1150 is open. The author has asked for agreement on five design decisions before starting phase 2. The comments clarify schema-check ordering and `expected_result` placeholder handling, but do not show that the five decisions have been accepted.
- The upstream `main` branch now has `optics_framework/api/keywords.py` and a shared `build_keywords` function. Its current `KEYWORD_SOURCES` is `(ActionKeyword, AppManagement, FlowControl, Verifier)`; `Database` is not included.
- The current `Optics` facade builds its session keywords through `build_keywords(session)`. The facade does not yet expose `run_query` / `assert_query` wrappers. This means adding Database to the shared registry and adding facade wrappers are separate integration tasks, not just edits to the existing direct component test.

## Recommended contribution strategy

Keep the contribution small, but align it with the shared data-step direction:

1. **Wait for the design/branch boundary to become clear.** Do not stack on the current dirty PR head or duplicate an implementation that may be rebased.
2. **Preserve the project-runner regression test as the core contribution.** Its purpose remains to prove that a database-only project works through the public `run_project` path, not merely when `Database` is instantiated directly.
3. **Add shared-registration coverage only after the upstream integration lands.** The test should prove that `Database` is exposed through `build_keywords` / `KEYWORD_SOURCES`, not only through hand-registration in one runner.
4. **Treat Optics facade wrappers as a separate acceptance item.** If maintainers expect the Python library / Robot / generated suite entry points to support database keywords, cover `run_query` and `assert_query` through the facade in a focused follow-up. Avoid expanding the runner test into a large all-entry-points test.
5. **Use the shared expectation parser if issue #1150's decision is accepted.** Preserve existing examples such as `>= 1`, but verify the final syntax and compatibility against the merged implementation rather than coding to a proposal.
6. **Re-fetch current upstream files and tests immediately before implementation.** PR #752's current head and main may have moved since this audit.

## Open decisions in issue #1150

| Decision | Proposal in #1150 | Current status in the discussion fetched 2026-12-03 |
|---|---|---|
| Where connections and checks live | Connections in `config.yaml`; API calls and expectations in API files | Awaiting agreement |
| Environment values in API files | `${ENV:NAME}` and `${ENV:NAME:-default}` | Awaiting agreement |
| One expectation language | `$` conditions through `common/expression.py`; read `>= 1` as `$ >= 1` | Awaiting agreement |
| Error family | One `E10xx` family for data checks | Awaiting agreement |
| Entry points | Runner, `dry_run`, library and `optics live` first; then decide MCP, `optics serve`, `optics generate` | Awaiting agreement |

Additional clarification already made in the issue comments:
- A check should run expected status, then `json_schema`, then value checks, and only then extract values.
- While `Assert API` waits, schema/check failures should mean “not yet”; timeout should report the last failure/value.
- `expected_result` should remain outside environment-placeholder expansion; only endpoint, headers and body are expanded.
- The author accepted a contributor's offer to implement `expected_result.max_ms` per attempt. This is adjacent design work, not part of our regression-test scope.

## Proposed regression-test shape

Use a temporary directory and temporary SQLite database. Reuse existing upstream fixture conventions rather than inventing a new project format.

1. Create a SQLite file with a small known table and deterministic rows.
2. Create the minimum project files using the current conventions from `tests/units/helpers/test_execute.py`.
3. Configure one enabled database in `config.yaml`; keep credentials local to the test and use no external service.
4. Define a database-only test journey.
5. Execute it through `run_project(str(tmp_path), use_printer=False)`.
6. Inspect the query report and JUnit report using their actual current output paths and schemas.

### Core assertions

- `Run Query` returns the expected value.
- `store_as` makes the result available to a later step.
- `Assert Query` passes for a matching expected value.
- A deliberately incorrect assertion makes the project run fail.
- Query and JUnit reports record the corresponding success/failure outcome.
- If the final shared expectation parser is adopted, include a representative expression using its canonical syntax.

### Separate integration assertions (only if the merged design requires them)

- `build_keywords` registers Database consistently for supported entry points.
- The `Optics` facade exposes the agreed database methods.
- Entry points not included in the agreed first phase (MCP, `optics serve`, `optics generate`) remain out of scope unless maintainers explicitly request them.

## Safety and correctness caveat

Do not claim database checks are read-only merely because the connection is closed or rolled back after execution. The PR review raised a concrete concern that DDL may take effect before a post-execution result-shape check, including under SQLite transaction behavior and databases with implicit DDL commits. Verify the final implementation enforces read-only access before executing statements. Keep any destructive-statement test isolated to a temporary database.

Also verify before implementation whether earlier PR review findings remain open, especially:
- finite timeout validation;
- secret masking before JSON serialization;
- atomic report replacement;
- filtering multiple configured database keys correctly;
- malformed SQLAlchemy URL handling;
- complete query results versus explicitly marked report previews;
- preserving query history across live registry rebuilds.

These are audit items, not an instruction to take on every fix in this contribution.

## Acceptance checklist

- [ ] Maintainer/design direction on issue #1150 is clear enough to avoid implementing against a moving proposal.
- [ ] PR #752 has been rebased or merged; current head and base are re-fetched.
- [ ] Confirm whether maintainers want a stacked PR or a post-merge contribution.
- [ ] Recheck current fixture syntax, report paths, and expected-result grammar.
- [ ] Confirm Database registration through the shared keyword builder.
- [ ] Confirm the agreed Optics facade scope.
- [ ] Add the focused database-only `run_project` regression test.
- [ ] Run the focused test, related database/runner tests, and repository lint/format checks.
- [ ] Submit upstream only after the contribution route is clear and the user explicitly approves.

## Out of scope

This contribution does not implement the complete API + database data-step proposal, `Assert API`, environment expansion, a new error family, MCP support, shared-server security, or all outstanding PR #752 review fixes. Those are separate pieces requiring maintainer direction.
