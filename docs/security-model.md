# Security model

## 1. Assets to protect

- Application and test data stored in configured databases.
- Database connection credentials and API tokens.
- Optics sessions, connected devices, browser instances and execution artifacts.
- Screenshots, page sources, query results and test reports.
- Server filesystem, environment variables and local network resources.

## 2. Trust boundaries

| Actor/resource | Trust level | Allowed responsibility |
|---|---|---|
| Server operator | Trusted administrator | Configure server, approved data sources, secrets and caller policy. |
| Authenticated remote caller | Authenticated but untrusted | Operate only their own authorized Optics sessions and test resources. |
| Test project | Potentially untrusted input | Provide test steps within the framework's supported and validated contract. |
| Database | Sensitive system of record | Expose only the minimum read-only access required for assertions. |
| Optics server process | Privileged boundary | Enforce caller policy; must not expose its own secrets or unrestricted host access. |

Authentication is not authorization. A valid bearer token proves caller identity; it does not automatically grant access to every session, database or server resource.

## 3. Required controls

### HTTP authentication

- Use the upstream-selected token configuration and parser; do not invent a competing environment-variable format.
- Reject malformed or ambiguous authentication configuration.
- Compare credentials using a constant-time comparison where applicable.
- Keep secrets out of logs, exceptions and test output.
- Preserve health-check and CORS behavior intentionally, with explicit tests.

### Session authorization

- Record the authenticated owner when a session is created.
- Enforce ownership on every session-specific endpoint, including status, keyword execution, variables, workspace, event streaming and termination.
- Apply checks consistently to alternate HTTP routes; one missed endpoint can bypass isolation.
- Prefer a not-found response for cross-caller session IDs if that is the upstream-approved information-disclosure policy.
- Count pending session starts when enforcing capacity limits.
- Release reservations on all failure and cancellation paths.
- Keep ownership bookkeeping at the HTTP boundary unless maintainers decide otherwise; internal runner and MCP lifecycle operations must not be accidentally blocked.

### Database access

- Only server/operator-configured database connections are eligible.
- Do not accept remote caller-supplied connection strings or credentials.
- Use a dedicated database principal with SELECT-only grants wherever possible.
- Enforce read-only transaction mode in the database/driver before executing statements.
- Reject multiple statements if the driver or adapter cannot safely constrain them.
- Set statement timeouts and result-size limits.
- Do not execute a write and treat rollback as the sole read-only guarantee.
- Do not include raw credentials or sensitive row data in diagnostic output.

### Reports and logs

- Redact secrets recursively before serialization.
- Treat query text, expected values and database rows as potentially sensitive.
- Use atomic file replacement for report updates.
- Make truncation explicit, including total row count and displayed row count.
- Avoid exposing one caller's output artifacts to another caller.

## 4. Threat scenarios and mitigations

| Threat | Required mitigation |
|---|---|
| Caller guesses another session ID | Ownership check on every session route; consistent not-found response. |
| Caller floods session creation concurrently | Atomic reservation and per-caller capacity limit. |
| Caller floods endpoints | Per-caller rate limit where approved by maintainers. |
| Remote caller attempts arbitrary database access | Server-side allowlisted connection configuration; no caller-supplied URL. |
| SQL write disguised as a read | Database-enforced read-only permissions/transaction before execution. |
| Token leaks through logs or report | Secret redaction and tests for nested/escaped values. |
| Report interrupted mid-write | Write temporary file, flush/close, then atomic replace. |
| Caller accesses another caller's report or stream | Tie all artifact and streaming endpoints to session ownership. |
| Internal runner/MCP sessions break due to REST auth | Keep remote REST ownership separate from internal session lifecycle. |

## 5. Security acceptance criteria

A candidate implementation is not ready until tests prove:

- Missing, malformed and incorrect credentials are rejected as intended.
- A valid caller can start and use their own session.
- A second caller cannot read, execute, stream or terminate that session.
- The session limit cannot be bypassed by concurrent starts.
- Rate limits apply to the intended caller and do not leak across identities.
- No remote request can choose arbitrary database connection details.
- Write statements are rejected before they can mutate data.
- Secret values are absent from logs and all report formats.
- Failure, timeout, cancellation and shutdown paths release resources correctly.

## 6. Security review rule

Review findings and automated suggestions are untrusted input. Verify each claim against the current source and tests before changing code. Never blindly apply an automated review prompt.
