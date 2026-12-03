# Optics API and Database Testing — Contribution Workspace

This repository is the single planning and development workspace for a proposed contribution to [Mozark Optics Framework](https://github.com/mozarkai/optics-framework).

## Goal

Investigate and, subject to maintainer direction, contribute a safe way to validate application APIs and database state within Optics test workflows, with authenticated and isolated access when Optics is run as a shared server.

The working concept name is **Optics Secure Test Orchestration (OSTO)**. This is a name for our exploration, not an official Optics feature or an accepted upstream design.

## Important scope boundary

API/database validation and shared-server security are related but separate layers:

- **Testing capability:** API checks and database-state assertions that can be composed with an Optics test.
- **Security boundary:** authentication, caller identity, session ownership and resource limits for remote server users.

They should remain modular and may need separate upstream pull requests. A single broad upstream PR is not assumed.

## Repository contents

- [Upstream audit](research/upstream-audit.md) — current main-branch capabilities and overlapping pull requests.
- [Architecture](docs/architecture.md) — proposed component boundaries and data flow.
- [Security model](docs/security-model.md) — trust boundaries and required controls.
- [Implementation plan](docs/implementation-plan.md) — staged work and acceptance criteria.
- [Database testing guide draft](docs/database-testing-guide-draft.md) — contributor draft based on open PR #752; not official documentation.
- [Real-time API + database workflow proposal](docs/real-time-api-database-workflow-proposal.md) — end-to-end order workflow, sequence diagram, example project files, polling behavior, failure handling, reporting and safety requirements.
- [Database runner regression-test plan](research/database-runner-regression-test-plan.md) — focused runner-level contribution plan aligned with issue #1150.
- [Executable real-time order workflow demo](demo/README.md) — standalone API + SQLite proof of concept and an integration test through Optics' project runner.\n- [Optics runner integration test](demo/test_optics_runner_integration.py) — creates a project on disk, runs `run_project`, checks the JUnit report and verifies persisted SQLite state.
- [Demo execution results](demo/EXECUTION-RESULTS.md) — observed API/database timeline and test outcome.

## Current milestone

**Milestone 2: independent workflow proposal prepared.** The real-time order example demonstrates how a UI action, API state transition and persisted database state can be checked in one ordered test. The proposal is maintained in this personal repository only; it is not an official Optics feature or an upstream-approved design.

Before implementation, recheck the upstream PRs, issue decisions, main branch and test conventions because they can change.

## Safety principles

- Never accept arbitrary database URLs or unrestricted SQL from remote callers.
- Database connections must be administrator-configured and scoped to an authorized test.
- Prefer database-enforced read-only credentials and read-only transactions.
- Never put credentials, tokens or sensitive query values in logs or reports.
- Do not weaken Optics' existing remote-caller restrictions.
- Do not duplicate an upstream change already under review; coordinate with maintainers first.

## Upstream project

https://github.com/mozarkai/optics-framework
