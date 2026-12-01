# Optics upstream compatibility audit

**Snapshot date:** 2026-12-01  
**Upstream:** [mozarkai/optics-framework](https://github.com/mozarkai/optics-framework), default branch `main`  
**Purpose:** identify existing functionality and work already under review before proposing code changes.

> This is a point-in-time research note, not a claim that upstream PRs will remain open or unchanged. Recheck all links and current diffs immediately before implementation.

## 1. Findings at a glance

| Area | What exists on upstream `main` in this snapshot | Work already in progress | Our conclusion |
|---|---|---|---|
| API test execution | The framework has API-related project data and execution pathways; its main API package does not expose the database-testing API proposed in PR #752. | No specific API-testing PR was confirmed in this audit. | Inspect existing API keywords and data model before proposing new API behavior. |
| Database assertions | No `api/database.py`, `common/database_interface.py`, or `engines/databases/` package appeared in the current main tree listing. | [PR #752](https://github.com/mozarkai/optics-framework/pull/752) adds database query/assert keywords, SQLAlchemy integration and reporting. It was open and unmerged when checked. | Do not reimplement the PR. Review its current head and offer focused tests, fixes or docs only where maintainers need help. |
| HTTP authentication | Main has `OPTICS_API_TOKEN` bearer-token support, CORS allowlisting and Host validation. | [PR #878](https://github.com/mozarkai/optics-framework/pull/878) and [PR #907](https://github.com/mozarkai/optics-framework/pull/907) both propose named caller tokens and session isolation, with overlapping scope. Both were open when checked. | Avoid starting a parallel implementation. Ask maintainers which approach they want consolidated. |
| Session isolation | The base server has session management; per-caller REST ownership is not implemented by the single-token guard alone. | The two PRs above add ownership checks and caller-specific limits using different implementation details. | Treat identity and session ownership as an HTTP authorization layer; preserve non-HTTP internal session use. |
| Reporting | Existing JUnit/event reporting is part of the framework. | PR #752 adds a separate database-query JSON report and JUnit keyword outcomes. | Prefer integrating with existing execution/reporting conventions instead of inventing a second test-runner. |

## 2. Relevant upstream files and boundaries

The current `CLAUDE.md` describes the main execution path:

1. Project files are discovered and parsed by the execution runner.
2. A session is created by `common/session_manager.py`.
3. `ExecutionEngine` builds the keyword registry through `api/keywords.py`.
4. Keywords run through the shared execution pipeline and publish events.
5. JUnit and event-stream handlers report outcomes.

This implies a new test capability should plug into the established keyword/session path rather than build a parallel orchestration engine.

Relevant current-main files inspected:

- `CLAUDE.md` — repository architecture and contributor guidance.
- `optics_framework/api/keywords.py` — keyword source registration boundary.
- `optics_framework/common/session_manager.py` — session lifecycle boundary.
- `optics_framework/common/http_guard.py` — bearer-token, CORS and Host guards.
- `optics_framework/common/expose_api.py` — REST API and session endpoints.
- `optics_framework/common/caller_policy.py` — restrictions on remote callers.
- `optics_framework/common/config_handler.py` — configuration parsing and validation.
- `optics_framework/common/execution.py` — execution lifecycle.

The main-branch HTTP guard inspected in this snapshot reads the single `OPTICS_API_TOKEN`. It also has CORS-origin and Host checks. Do not assume a pull request's behavior is already on `main`.

## 3. Database testing PR #752

[PR #752 — feat(database): check the application's database from a test](https://github.com/mozarkai/optics-framework/pull/752)

Status at snapshot: **open, not merged**.

The proposed PR adds:

- A database resource associated with an Optics session.
- A `DatabaseInterface` abstraction and SQLAlchemy engine.
- `Run Query` and `Assert Query` keywords.
- Polling assertions and `store_as` support.
- `db_queries.json` plus JUnit outcomes.
- Database-specific error codes.

Its stated security design is intentionally restrictive: database configuration is not exposed through remote `optics serve` or MCP request configuration, and the query engine is intended to be read-only.

### Review risks to verify against the current PR head

The PR has received automated security/review feedback. At least one GitHub Advanced Security comment flagged possible clear-text storage of sensitive information in the query report. Review discussions also raise concerns around report writing and secret handling.

Before proposing fixes, verify the exact current code and resolved status. In particular, test:

- Read-only enforcement before SQL reaches the database; a write statement must never execute and then be rolled back as the only safety barrier.
- Database-enforced read-only credentials or transaction mode, not only SQL text filtering.
- Recursive secret redaction before serialization, including nested result values and escaped content.
- Atomic report replacement so an interrupted write cannot corrupt the last valid report.
- Explicit behavior for result limits; do not silently misrepresent a truncated result as complete.
- Finite timeout validation and the zero-timeout edge case.
- Structured handling of malformed SQLAlchemy URLs and connection errors.
- Multiple enabled database configuration entries.
- Preservation of existing report history when sessions or live registries are rebuilt.
- Tests through the real project runner and keyword-registration boundary, not only isolated helper construction.

These are review checkpoints, not assertions that every issue remains unfixed.

## 4. Shared-server security PRs

### PR #878

[PR #878 — per-caller auth, session isolation and rate limiting](https://github.com/mozarkai/optics-framework/pull/878)

Status at snapshot: **open, not merged**. Its description says it closes issue #314.

Proposed behavior:

- Named API keys using `OPTICS_API_KEYS`.
- Caller identity associated with requests.
- Session ownership checks.
- Per-caller active-session cap.
- Per-caller request rate limiting.
- Health endpoint remains available for probes.

Its description says ownership and limits are applied around the REST server and that existing behavior remains opt-in.

### PR #907

[PR #907 — give each caller its own token, sessions and limit](https://github.com/mozarkai/optics-framework/pull/907)

Status at snapshot: **open, not merged**.

Proposed behavior:

- Named tokens using `OPTICS_API_TOKENS`.
- Caller identity via request context.
- Session ownership in the HTTP layer.
- Per-caller session caps, including in-flight reservations.
- Constant-time token comparison and startup configuration validation.

The PR body explicitly notes overlap with PR #899 and invites maintainers to fold useful parts together. It also states that session ownership is process-local and that cross-worker session migration is a separate concern.

### Implication

PR #878 and PR #907 overlap substantially but differ in environment-variable naming, rate-limiting scope and implementation details. Do not combine their designs by guesswork. Ask maintainers which PR is the preferred base and whether they want missing pieces folded into it.

The existing [issue #314](https://github.com/mozarkai/optics-framework/issues/314) was closed by an earlier bearer-token change. The remaining work should be tracked against the active issue/PR maintainers identify, rather than reopening a duplicate feature.

## 5. Recommended contribution strategy

1. Treat PR #752 as the database-testing implementation under review; look for a discrete, still-open gap where a small contribution is welcome.
2. Treat PR #878/#907 as competing or overlapping shared-server implementations; request maintainer direction before coding.
3. Keep database authorization and HTTP caller authorization separate:
   - HTTP caller identity controls which Optics sessions a remote user can access.
   - Database configuration and read-only credentials control which data a test can inspect.
4. Do not expose database connection strings, credentials or arbitrary SQL through remote session configuration.
5. Prefer small upstream contributions with focused tests over a large combined PR.

## 6. Links

- [Upstream repository](https://github.com/mozarkai/optics-framework)
- [Contributor architecture guide](https://github.com/mozarkai/optics-framework/blob/main/CLAUDE.md)
- [Database testing PR #752](https://github.com/mozarkai/optics-framework/pull/752)
- [Shared-server PR #878](https://github.com/mozarkai/optics-framework/pull/878)
- [Shared-server PR #907](https://github.com/mozarkai/optics-framework/pull/907)
- [Original shared-server issue #314](https://github.com/mozarkai/optics-framework/issues/314)
