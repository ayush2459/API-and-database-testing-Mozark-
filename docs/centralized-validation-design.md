# Centralized API + Database Validation — Technical Design

> Independent validation workspace for the existing Optics data-step proposal in [mozarkai/optics-framework#1150](https://github.com/mozarkai/optics-framework/issues/1150). This document is not an upstream specification and does not claim authorship of the maintainer's proposal.

## 1. Problem statement

An API response and a persisted database state are different observations.

An endpoint can return a successful response while the intended write is absent, delayed, duplicated, or inconsistent. A database query can independently show stored data, but running API and database checks as disconnected jobs weakens the causal link between the action and the state it was meant to create.

The validation target is therefore one ordered project run that can:

1. perform an API action;
2. wait for the API-facing state to satisfy an expectation;
3. wait for the system-of-record database state to satisfy its own expectation;
4. retain both verdicts and diagnostic evidence in the same test execution.

## 2. Proposed capability

The working design follows the data-step model already described in issue #1150:

| Concern | API source | Database source |
|---|---|---|
| Action / retrieval | **Invoke API** | **Run Query** |
| Assertion | **Assert API** | **Assert Query** |
| Wait behavior | Repeated safe API read until condition or timeout | Repeated read-only query until value or timeout |
| Expected result | JSONPath + expectation | Single SQL value + expectation |
| Evidence | API detail logs / HAR and runner report | db_queries.json and runner report |

The centralization is at the project-runner level: both source types participate in one ordered workflow and one test result. The source-specific transports remain separate.

## 3. End-to-end sequence

~~~mermaid
sequenceDiagram
    autonumber
    participant T as Optics project runner
    participant A as Order API
    participant S as Application service
    participant D as SQLite system of record
    participant R as Test reports

    T->>A: Invoke API — POST /orders
    A->>S: Create order
    S->>D: Insert pending order
    A-->>T: 201 + order_id
    loop Until database expectation matches
        T->>D: Assert Query — SELECT status
        D-->>T: pending / processing / shipped
    end
    T->>D: Assert Query — shipment count = 1
    D-->>T: 1
    loop Until API expectation matches
        T->>A: Assert API — GET /orders/{id}
        A-->>T: pending / shipped (read-model lag)
    end
    T->>R: JUnit + database query evidence + API logs
~~~

The proof fixture deliberately introduces a short API read-model delay after the system-of-record row changes. This makes the two wait paths observable rather than allowing both assertions to pass immediately.

## 4. Execution flow

~~~mermaid
flowchart TD
    A([Start project run]) --> B[Load config.yaml and api.yaml]
    B --> C[Invoke API: create order]
    C --> D{API request accepted?}
    D -- No --> X[Record API failure]
    D -- Yes --> E[Extract order_id]
    E --> F[Assert Query: wait for order status]
    F --> G{Database status shipped?}
    G -- No before timeout --> Y[Record database timeout]
    G -- Yes --> H[Assert Query: shipment count = 1]
    H --> I{Exactly one shipment?}
    I -- No --> Z[Record database mismatch]
    I -- Yes --> J[Assert API: wait for API status]
    J --> K{API status shipped?}
    K -- No before timeout --> W[Record API assertion failure]
    K -- Yes --> L[Write execution reports]
    X --> L
    Y --> L
    Z --> L
    W --> L
    L --> M([End with one project verdict])
~~~

## 5. Component boundaries

~~~mermaid
flowchart LR
    subgraph Project["Optics project"]
      C[config.yaml]
      A[api.yaml]
      M[modules.csv]
      T[test_cases.csv]
    end
    subgraph Runner["One Optics run_project execution"]
      F[Flow-control / API keywords]
      DB[Database keywords]
      S[Shared session and ordered runner]
      F --> S
      DB --> S
    end
    subgraph Sources["Application sources"]
      HTTP[HTTP API]
      SQL[SQLAlchemy database adapter]
    end
    subgraph Evidence["Execution evidence"]
      J[JUnit report]
      Q[db_queries.json]
      H[API detail logs / HAR]
      E[Machine-readable evidence manifest]
    end
    C --> S
    A --> F
    M --> S
    T --> S
    F --> HTTP
    DB --> SQL
    S --> J
    DB --> Q
    F --> H
    S --> E
~~~

The shared runner coordinates order and final verdict. The HTTP and SQL adapters continue to own their respective protocols and validation details.

## 6. Positive and negative controls

### Positive control

- POST /orders creates one order.
- The database status progresses from pending to processing to shipped.
- A shipment row is persisted exactly once.
- Assert Query waits for the system-of-record state.
- Assert API waits for the delayed API read model.
- Both source-specific checks pass in the same project execution.

### Negative control

- The API read model still reaches shipped.
- The fixture intentionally omits the shipment insert.
- Assert API passes.
- Assert Query expects one shipment row and fails.
- The project must fail even though the API-only assertion passed.

The negative control is essential: it demonstrates the practical gap that centralized API/database validation is meant to detect.

## 7. Evidence contract

A proof run is considered complete only when the CI artifact contains:

- pinned API prototype and database implementation commit SHAs;
- the merge base and combined validation revision;
- the actual pytest result;
- the generated Optics JUnit report;
- the generated db_queries.json;
- the positive-control machine-readable evidence;
- the negative-control machine-readable evidence;
- a scan confirming the fixture token is absent from Optics output files.

A workflow configuration or a green status badge alone is not sufficient evidence. The raw artifact and exact source revisions must be inspectable.

## 8. Security and safety boundaries

This is a local, isolated test fixture, not a production database access design.

- The HTTP service binds to loopback only.
- The SQLite database is created in a temporary test directory.
- Database statements are fixed SELECT statements authored in the test.
- No remote caller chooses a database URL or arbitrary SQL.
- Credentials are supplied through CI environment variables, not committed in project files.
- The test scans Optics output files for the fixture token.
- The database branch's SQLAlchemy adapter is used only for read queries in this proof.

The current database PR's read-only implementation still needs independent security review before production adoption. This proof does not certify its transaction semantics or remote-server security.

## 9. Compatibility bridge and limitations

The API data-step prototype and database implementation are maintained on separate branches and have conflicts in several core files. The CI preparation script combines pinned revisions temporarily, preserving the newer API prototype architecture and porting only the database capability required by the local project runner:

- Keep the API prototype's newer ErrorSpec registry and add database error category/codes E1001–E1003.
- Keep the API prototype's shared build_keywords registration path and register Database there; do not add Database to KEYWORD_SOURCES or expand the SDK facade.
- Extend OpticsBuilder with database configuration, lazy connection and cleanup.
- Extend Session setup/teardown to pass enabled database configuration and close the adapter.
- Preserve the API prototype's newer configuration validation while adding the databases field and dependency registration.
- Keep unrelated live.py and poetry.lock conflicts on the API prototype side; the test runner path is the only claimed target, and SQLAlchemy is installed as the declared optional extra.

The conflict list and exact source revisions are recorded in the evidence artifact. Any conflict outside the explicitly reviewed compatibility set stops the workflow.

This is an experimental compatibility bridge, not a proposed upstream merge commit. Current scope is the local CSV/YAML run_project path. This proof does not establish support in optics live, MCP, optics serve, the SDK facade, optics generate, or a released package.

## 10. Upstream relationship

The centralized data-step proposal is already tracked by the Optics maintainer in [issue #1150](https://github.com/mozarkai/optics-framework/issues/1150). The database implementation is under review in [PR #752](https://github.com/mozarkai/optics-framework/pull/752), while the API prototype is available at [Margesh06/optics-framework, prototype/data-steps](https://github.com/Margesh06/optics-framework/tree/prototype/data-steps).

This workspace's contribution is an independently reproducible combined validation fixture, positive/negative evidence, compatibility findings, and documentation. It does not claim the proposal is novel or that the combined capability has been accepted or merged upstream.
