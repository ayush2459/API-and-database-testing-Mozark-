# Implementation plan

## Milestone 1 — research and architecture baseline

**Status:** completed in this workspace on 2026-12-01.

Deliverables:

- [x] Initialize the single contribution workspace.
- [x] Record the upstream architecture and relevant source boundaries.
- [x] Identify the open database-testing PR and overlapping shared-server security PRs.
- [x] Define a modular architecture and security model.
- [x] Record implementation gates and maintainer questions.

This milestone is documentation/research only. It does not modify the upstream Optics repository and does not claim any upstream tests have been run.

## Milestone 2 — maintainer alignment and current-head review

**Goal:** select a contribution that is useful and non-duplicative.

Tasks:

1. Recheck PR #752, #878 and #907 status, head commits, changed files, comments and resolved review threads.
2. Confirm with maintainers which shared-server PR is the preferred implementation.
3. Ask whether there is a discrete review item or test gap an external contributor can own.
4. Confirm whether API checks are in scope for the first upstream contribution or should be deferred.
5. Record the chosen scope and acceptance criteria before coding.

**Exit criteria:** one bounded, maintainer-aligned contribution with no known duplicate PR.

## Milestone 3 — implementation branch and focused changes

**Goal:** implement only the selected gap in the upstream repository.

Rules:

- Follow the current `CLAUDE.md` and contributor instructions.
- Keep changes aligned with existing abstractions and naming.
- Do not combine unrelated database and HTTP-security changes in one large patch.
- Add regression tests at the real public boundary (runner or HTTP endpoint).
- Do not weaken existing caller policy, filesystem restrictions or remote configuration validation.
- Never commit secrets, local database files, screenshots containing private data or generated artifacts.

Candidate database test areas, subject to current PR #752 review:

- Read-only enforcement and malicious statement cases.
- Recursive secret redaction and CodeQL finding.
- Atomic report persistence.
- Timeout, result-size and multi-database configuration edge cases.
- Full project-runner integration tests.

Candidate shared-server test areas, subject to maintainer-selected PR:

- Full endpoint coverage for ownership checks.
- Concurrent session-start admission and cancellation handling.
- Caller-specific rate-limit behavior.
- Invalid authentication configuration fails closed.
- Internal/MCP lifecycle compatibility.

## Milestone 4 — validation

Run the upstream-prescribed checks on the selected branch:

- Focused unit tests for the changed behavior.
- Relevant broader unit suite.
- Formatting, linting and pre-commit hooks.
- Type/static checks required by the repository.
- Regression checks for existing behavior.

For security-sensitive changes, include negative tests and concurrency/failure-path tests. Record exact commands and results; never claim a test passed unless it was actually run.

## Milestone 5 — upstream pull request

- Open a focused PR against `mozarkai/optics-framework`.
- Explain the problem, the minimal solution and compatibility implications.
- Link the maintainer-selected issue using `Fixes #<issue>` only when it genuinely resolves that issue.
- Include test commands and actual results.
- Describe security assumptions and limitations.
- Respond to review feedback with verified, minimal changes.

## Current recommendation

Do not start a broad OSTO implementation yet. PR #752 already covers the central database-test capability, while PR #878 and #907 overlap on shared-server identity/session isolation. The most useful next step is to obtain maintainer direction and then take one narrowly scoped, reviewable gap.
