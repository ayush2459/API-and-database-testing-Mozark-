# Proposed architecture

**Working concept:** Optics Secure Test Orchestration (OSTO)  
**Status:** exploratory proposal; not an official Optics feature or maintainer-approved design.

## 1. Goal

Allow an Optics test to validate more than what appears on a screen. A single test flow should be able to check an application interaction, verify an API outcome where appropriate, and assert the resulting persisted database state.

When the framework is exposed as a shared server, authenticated callers must only access sessions and resources they are authorized to use.

## 2. Keep two concerns separate

The concept has two cooperating but independently maintainable layers.

### A. Test capability layer

Responsible for executing API and database assertions within an Optics test:

- Reuse the existing project runner, session lifecycle, keyword registry and reporting pipeline.
- Use explicit, typed configuration for approved API endpoints and database resources.
- Expose small test keywords with clear input/output contracts.
- Return structured outcomes that the existing runner can report.

### B. Shared-server security layer

Responsible for protecting remote access:

- Authenticate requests.
- Establish a stable caller identity.
- Authorize session read, execute, stream and terminate operations.
- Apply caller-specific session and request limits.
- Keep internal local/MCP execution behavior compatible.

The security layer must not become a second database permission system. Database access is controlled by administrator-approved database configuration and database credentials.

## 3. Conceptual flow

```text
Test author
    |
    v
Optics project configuration
    |
    v
Existing Optics runner and session
    |
    +---- UI / device keywords
    |
    +---- API checks (candidate capability)
    |
    +---- Database assertions (PR #752 work in progress)
    |
    v
Existing events and JUnit reporting

Remote team member
    |
    v
HTTP authentication
    |
    v
Caller identity + authorization
    |
    v
Session ownership / quotas
    |
    v
Existing Optics session and runner
```

## 4. API and database test contract

A future test flow may express:

1. Perform a UI or API action.
2. Wait for the application operation to settle.
3. Query an approved data source.
4. Compare the observed value with an expected value.
5. Report pass, fail or error through the normal Optics result model.

Database checks must use preconfigured connections. Remote callers must not be able to supply arbitrary connection strings, credentials, filesystem paths or unrestricted database configuration.

A database adapter should expose a narrow interface, such as:

- Connect lazily when first required.
- Execute an approved read-only query.
- Return a bounded, typed result.
- Close resources with the Optics session.
- Convert driver exceptions to structured framework errors.

The exact interface should follow the current state of PR #752 and maintainer feedback; do not create a competing abstraction prematurely.

## 5. Security and identity contract

For HTTP requests:

- Authentication produces a verified caller identity.
- Every session operation checks the caller against the session owner.
- Unknown and unauthorized session IDs should not disclose session existence.
- Session creation limits must account for in-flight starts to prevent concurrent over-admission.
- Rate limits should be applied at the intended caller boundary and tested through actual HTTP requests.
- Tokens are compared safely, never logged, and must not appear in reports.

For database operations:

- A caller can only use the database resources allowed by the server/operator configuration.
- Prefer a database account with SELECT-only privileges and read-only transaction enforcement.
- Do not rely solely on checking whether SQL begins with SELECT.
- Bound query execution time and returned data volume.
- Redact secrets and sensitive values before logs or report serialization.

## 6. Reporting

Prefer the existing Optics event/JUnit model for pass/fail/error outcomes. If a database-specific JSON artifact is retained (as proposed in PR #752), it should:

- Include enough metadata to diagnose the check without exposing secrets.
- Distinguish full row counts from displayed/truncated rows.
- Be written atomically.
- Preserve prior report entries across session lifecycle operations.
- Avoid serializing raw credentials, tokens or unredacted sensitive result values.

## 7. Explicit non-goals

- Building a new standalone test runner.
- Giving remote callers arbitrary SQL or database administration access.
- Replacing Optics' existing session manager.
- Rewriting the HTTP server authentication work already under review.
- Claiming full team-wide distributed session state; the reviewed PR #907 describes process-local ownership, and cross-worker migration is separate work.

## 8. Architecture decision still required

Before implementation, ask maintainers:

1. Is PR #752 the intended database-testing implementation to build on?
2. Which of PR #878 or #907 should be treated as the shared-server security base?
3. Should API-level assertions be part of the same contribution, or should the first contribution focus strictly on database validation?
4. Which exact tests or review items would maintainers welcome an outside contributor to take?
