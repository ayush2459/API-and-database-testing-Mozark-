# Milestone 2 — contribution selection

**Decision date:** 2026-12-01  
**Status:** candidate selected; maintainer alignment still required  
**Workspace:** `ayush2459/API-and-database-testing-Mozark-`

## Candidate A — database project-runner contract test

**Upstream reference:** [mozarkai/optics-framework PR #752](https://github.com/mozarkai/optics-framework/pull/752)

### Why this is the best candidate

PR #752 adds database query/assert keywords, SQLAlchemy integration and query reporting. Its CodeRabbit review explicitly identifies a test-boundary weakness: the existing test constructs the database API directly and bypasses project configuration loading, keyword registration and `store_as`.

A project-runner regression test would validate the feature the way an Optics user invokes it. It can cover:

1. A minimal database-only project/configuration using a temporary SQLite database.
2. Keyword discovery/registration through the normal runner.
3. `Run Query` returning the expected value.
4. `store_as` making that value available to a later step.
5. `Assert Query` passing and failing with the correct outcome.
6. Query report/JUnit outcome generation.
7. A write attempt being refused without changing persisted data, once the PR's read-only behavior is verified.

### Important dependency

This test depends on the implementation proposed in PR #752, which is still open and unmerged in the snapshot. It should not be submitted as a standalone PR against `main` until the feature lands, unless maintainers explicitly want a stacked PR based on the feature branch.

### Required maintainer confirmation

Before writing code against upstream, ask the PR author/maintainers:

- Would a contributor-owned runner-boundary test be useful for PR #752?
- Should it be submitted as a stacked PR targeting the database feature branch, or wait until the feature is merged?
- Which test helper and fixture conventions should the contribution follow?
- Is the test-line budget mentioned in the PR still a constraint, and can integration coverage live in a different test tier?

## Candidate B — database user documentation

PR #752 says user documentation for the new database keywords has not yet been written. This is a possible follow-up, but it depends on the final accepted configuration and keyword behavior. Do not document an unstable interface before the PR author/maintainers confirm it.

## Shared-server security — deferred

The shared-server security feature is not selected as the next code task because the following PRs overlap:

- [PR #878](https://github.com/mozarkai/optics-framework/pull/878)
- [PR #907](https://github.com/mozarkai/optics-framework/pull/907)
- [PR #899](https://github.com/mozarkai/optics-framework/pull/899)

PR #907's description is more explicit about HTTP-only ownership, in-flight session reservations and process-local limits, but maintainers must decide which implementation to retain. Do not open another competing implementation.

## Decision

**Recommended first upstream contribution:** the real project-runner database contract test for PR #752.

**Do not start upstream implementation until maintainers confirm the contribution path.** The user's workspace can prepare the test design and review checklist in the meantime, but an independent test cannot validate unmerged feature code on upstream `main`.

## Suggested maintainer message

> Hi! I reviewed PR #752 and noticed the current database test constructs the database component directly, so it does not exercise the real project configuration, keyword registration or `store_as` path. I'd like to contribute a focused database-only project-runner regression test that validates those user-facing contracts, including query results and reporting. Would this be useful? If so, would you prefer a stacked PR against the feature branch or a contribution after the feature is merged? I'll follow the repository's test conventions and keep the change focused.
