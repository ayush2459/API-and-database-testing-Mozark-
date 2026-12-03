# Proposed real-time API + database validation workflow

> **Status:** Independent proposal maintained in this personal workspace. This is a design response to upstream PR [#752](https://github.com/mozarkai/optics-framework/pull/752) and issue [#1150](https://github.com/mozarkai/optics-framework/issues/1150). It is not an accepted Optics design, does not modify upstream, and uses proposed syntax where the upstream discussion is still open.

## 1. The problem this workflow solves

A UI test can prove that a button was clicked and a success message appeared. It cannot, by itself, prove that the backend accepted the operation or that the correct state was persisted.

A useful end-to-end test should observe the same business operation across three layers:

1. **UI action:** a user performs an action in the application.
2. **API state:** the backend exposes the operation's current state.
3. **Database state:** the expected record is eventually persisted.

The workflow should run inside one Optics project/session, preserve step order, and report each check through the normal test result pipeline.

## 2. Proposed example: place an order and verify shipment

**Scenario:** A user places an order in a web application. The UI confirms the request was submitted. The backend processes the order asynchronously. The test waits until the API reports `shipped`, then verifies that the shipment record exists in the database.

### Real-time sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Optics as Optics Runner
    participant UI as Web Application
    participant API as Order API
    participant DB as Application Database
    User->>Optics: Start test case
    Optics->>UI: Open order page and submit order
    UI->>API: POST /orders
    API->>DB: Create order (pending)
    DB-->>API: Order ID
    API-->>UI: 201 Created
    UI-->>Optics: Submission confirmation
    Note over Optics,API: Assert API polls a safe GET endpoint
    loop Until shipped or timeout
        Optics->>API: GET /orders/{order_id}
        API->>DB: Read order status
        DB-->>API: pending / processing / shipped
        API-->>Optics: Current status
    end
    Note over Optics,DB: Assert Query polls the approved read-only database
    loop Until shipment row exists or timeout
        Optics->>DB: SELECT shipment by order_id
        DB-->>Optics: 0 rows, then 1 matching row
    end
    Optics-->>User: Test passed + unified report
```

This is “real-time” in the sense that the test observes changing application state during execution rather than checking only a fixed snapshot. It does not require a websocket or a separate streaming service. Polling is explicit, bounded, and limited to safe reads.

## 3. Proposed project files

The following is illustrative syntax based on the direction in issue #1150 and the existing database configuration concept in PR #752. It must be reconciled with the final merged grammar before use.

### `config.yaml`

Connections belong in project configuration, not inside individual test steps. The database entry should refer to a dedicated read-only account.

```yaml
databases:
  - orders_db:
      enabled: true
      url: ${ORDERS_DB_READONLY_URL}
      # The URL should use a database account with SELECT-only privileges.
```

API collection definitions belong in the API project file. Environment values are shown using the proposed `${ENV:...}` syntax from issue #1150.

### `test_data/api.yaml`

```yaml
api:
  collections:
    shop:
      name: Shop API
      base_url: ${ENV:SHOP_API_URL}
      global_headers:
        Authorization: Bearer ${ENV:SHOP_API_TOKEN}
      apis:
        order_status:
          name: Read order status
          endpoint: /orders/${order_id}
          request:
            method: GET
```

The example intentionally defines only a read operation for polling. The test must not repeat the order-creation POST while waiting.

### `modules/modules.csv`

```csv
module_name,module_step,param_1,param_2,param_3
Place and Verify Order,Press Element,Place Order Button,,
Place and Verify Order,Assert API,shop.order_status,$.status,$ == 'shipped',timeout=90
Place and Verify Order,Assert Query,SELECT COUNT(*) FROM shipments WHERE order_id = '${order_id}',>= 1,timeout=30
```

The exact number and placement of CSV columns, parameter grammar, variable interpolation, and keyword names must be verified against the implementation that eventually lands. This is a workflow sketch, not a claim that this exact file currently executes.

## 4. Live execution timeline

| Stage | What Optics does | What the test observes | Expected result |
|---|---|---|---|
| 1. Setup | Loads project config, API definitions and approved DB connection | No business operation yet | Resources validated; secrets remain masked |
| 2. UI action | Clicks Place Order | UI submission confirmation | The application accepts the user's action |
| 3. API wait | Repeats the configured GET request until timeout | `pending → processing → shipped` | API expectation becomes true |
| 4. DB wait | Repeats the read-only SQL assertion | `0 rows → 1 matching shipment` | Persisted state becomes visible |
| 5. Report | Emits one outcome per test step | Pass/fail, duration, attempts, safe diagnostic detail | Standard test and JUnit result |

Illustrative timing only (not a performance promise):

```text
T+0s    User submits order
T+1s    UI confirms request accepted
T+2s    API status = pending
T+5s    API status = processing
T+9s    API status = shipped       -> Assert API passes
T+10s   DB shipment count = 0
T+11s   DB shipment count = 1      -> Assert Query passes
T+11s   Overall test = PASS
```

Actual polling interval, timeout behavior, and attempt count must be configurable or follow the framework's agreed shared polling policy. The timeline is explanatory, not a benchmark.

## 5. Shared execution contract

The proposal follows the three-part data-step model in issue #1150:

| Part | Responsibility | Example |
|---|---|---|
| Source | Fetch an observation from an approved system | API GET or database SELECT |
| Expectation | Evaluate the observed value | `$ == 'shipped'` or `$ >= 1` |
| Wait | Retry safe reads until the expectation passes or deadline expires | `timeout=90` |

A common evaluator and polling implementation should be reused by API and database assertions rather than maintaining two separate comparison grammars and retry loops.

### Expected check order for an API response

1. Verify HTTP status.
2. Validate `json_schema`, if configured.
3. Evaluate value/JSONPath expectations.
4. Store extracted values only after the response passes all required checks.

During `Assert API`, a temporary schema or value mismatch should be treated as “not ready yet”; on timeout, report the last observed failure. This ordering is consistent with the clarifications already made in the issue discussion.

## 6. Failure behavior

| Failure | Expected behavior |
|---|---|
| API endpoint unavailable | Retry only when the configured wait semantics permit; report timeout/last failure |
| API returns `pending` | Continue polling the safe GET |
| API response violates schema | Do not extract values; continue waiting if this is an `Assert API` attempt; report last schema failure on timeout |
| API returns `shipped`, DB row not yet visible | Continue the database assertion until its own timeout |
| DB connection fails | Return a structured source/connection error; do not expose the connection string |
| SQL query fails | Return a structured query error; mask sensitive values |
| Expected DB state never appears | Fail with expected condition, safe observed result, attempts and elapsed time |
| Timeout is invalid or non-finite | Reject before entering the polling loop |
| Report write fails | Preserve the previous report; do not leave a partially written artifact |

The issue proposes one `E10xx` error family for data checks. The exact mapping should follow maintainer agreement and the final implementation.

## 7. Safety requirements

These are requirements of this proposal, not optional optimizations:

- **No arbitrary remote database URLs.** The server/operator configures approved connections. A remote caller selects only a resource already authorized for the project/session.
- **Database-enforced read-only access.** Use a SELECT-only database account and read-only transaction/database controls where supported. Do not rely on checking whether SQL begins with `SELECT`, checking `returns_rows` after execution, or hoping rollback undoes DDL.
- **Safe polling.** Repeat GET by default. Do not repeat POST/PUT/PATCH/DELETE unless an API definition explicitly declares that operation safe to repeat and maintainers agree on the semantics.
- **Bounded execution.** Apply connection, statement and overall wait timeouts; cap result sizes and clearly distinguish complete results from report previews.
- **Secret handling.** Redact before serialization and logging. Never write API tokens, DB URLs, passwords or raw authorization headers to logs, JSON reports, JUnit properties or live-save files.
- **Atomic reports.** Write a complete temporary artifact and replace the previous report atomically where supported.
- **Session lifecycle.** Close DB resources on session termination and preserve report history across live registry rebuilds.
- **Least privilege.** The test identity must not be able to modify production data.

## 8. Reporting proposal

Keep the normal Optics test/JUnit report as the source of pass/fail truth. A data-step line should contain enough information to debug without exposing secrets:

```text
PASS  Assert API
      source: shop.order_status
      observed: status matched expected value
      attempts: 4
      elapsed: 8.7s

PASS  Assert Query
      source: orders_db
      observed: 1 matching row
      attempts: 2
      elapsed: 1.1s
```

The API detail and database query artifacts may remain as diagnostic sidecars, but should use the same masking rules and avoid duplicating sensitive payloads. The report should say when row previews are truncated.

## 9. Entry-point rollout

Avoid trying to expose every feature through every entry point in one change.

| Phase | Scope | Acceptance |
|---|---|---|
| 0 | Database PR integration and runner regression test | Database-only project succeeds through `run_project`; query/store/assert/report path is covered |
| 1 | Shared keyword registry | Database keywords are registered consistently through `build_keywords` for the agreed entry points |
| 2 | Optics facade | Agreed `run_query` / `assert_query` wrappers are available and tested |
| 3 | Unified expectation + polling | API and DB assertions share evaluator and wait semantics without breaking existing tests |
| 4 | Real-time API assertion | `Assert API` safely polls GET and never repeats non-idempotent calls by default |
| 5 | Unified reporting and remaining entry points | JUnit/report line is consistent; MCP, `optics serve`, `optics generate` are added only after their security and lifecycle contracts are agreed |

Phase boundaries may change based on upstream maintainer decisions. The smallest valuable first contribution remains a database-only runner-level regression test, not a full rewrite.

## 10. How we can validate this proposal from our side

Before proposing implementation details upstream, build a local proof-of-concept in this personal workspace or a separate experimental branch:

1. Use a tiny sample order service with an API and SQLite/PostgreSQL test database.
2. Trigger order creation once.
3. Make the API return `pending` before it transitions to `shipped`.
4. Insert the shipment row asynchronously after a short controlled delay.
5. Drive the sequence with a test harness that records timestamps and attempt counts.
6. Verify success, API timeout, DB timeout, connection failure, schema mismatch and secret redaction.
7. Verify that polling never repeats the order-creation POST and that a write/DDL attempt cannot alter the database.
8. Capture a timeline and sanitized report as evidence.

This proof-of-concept validates the workflow and failure semantics. It does **not** prove compatibility with Optics until the same scenario is implemented against the final upstream APIs and test conventions.

## 11. Decisions still open

The proposal intentionally does not present issue #1150's five decisions as accepted. Before upstream implementation, confirm:

- whether connections remain in `config.yaml` and API calls in API files;
- the exact environment variable syntax;
- the shared expression grammar and backwards compatibility for `Assert Query`;
- the shared `E10xx` error mapping;
- the first supported entry points;
- the API retry safety declaration and polling interval policy;
- whether a unified report line is required in the first implementation phase.

## 12. Recommendation

Build and demonstrate the order workflow as a small proof-of-concept first. Keep the Optics contribution incremental:

1. Prove the business workflow with a deterministic test service.
2. Implement the database runner regression test against the final #752 integration.
3. Add shared keyword registration and facade support only to the agreed scope.
4. Align API and database expectations/polling with the accepted data-step design.
5. Submit separate, focused upstream changes only when they are non-duplicative and the user approves.

This gives maintainers a concrete end-to-end workflow, visible timing, failure behavior and security requirements instead of only a list of proposed keywords.
