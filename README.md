<div align="center">

# Optics API + Database Validation Lab

**Problem-led proposal · Reproducible runner experiments · Evidence-first contribution workspace**

[Upstream Optics](https://github.com/mozarkai/optics-framework) · [Design discussion #1150](https://github.com/mozarkai/optics-framework/issues/1150) · [Database PR #752](https://github.com/mozarkai/optics-framework/pull/752)

</div>

---

## Why this repository exists

A successful API response does not, by itself, prove that the intended data was persisted correctly.

An endpoint may return success while a database write is missing, delayed, duplicated, or inconsistent. API checks and database checks are useful independently, but the stronger validation is to execute both in one ordered test workflow and produce one coherent result.

This repository is a personal, evidence-driven workspace for investigating that problem in **Mozark Optics Framework**. It contains executable examples, runner integration tests, compatibility experiments, architecture diagrams, CI workflows, and an evidence ledger.

> **Important:** The centralized data-step concept is already being discussed by the Optics maintainer in issue #1150. This workspace does not claim to have invented that proposal. Our goal is to independently validate the combined workflow, produce reproducible proof, document compatibility findings, and give maintainers useful evidence.

## At a glance

| Area | Current position |
|---|---|
| Standalone API + SQLite scenario | Implemented |
| API scenario through Optics project runner | Previously verified in GitHub Actions |
| Optics Assert Query implementation | Exists in separate, unmerged PR #752 |
| Combined Assert API + Assert Query in one project run | **Verified in CI — 16 tests passed** |
| Positive and negative controls | Included in the combined proof test |
| Upstream repository changes | None made by this workspace |

### Verified combined proof

**PASS** — [GitHub Actions run #47043304213](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47043304213) completed with **16 tests passed**.

[Inspect the raw evidence artifact](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47043304213/artifacts/15688923908)

The same Optics run_project execution performed Invoke API, two Assert Query checks, and Assert API. The positive control persisted one shipment row and passed. The negative control let the API report shipped but omitted the shipment row; Assert API passed and Assert Query failed with E1003. Both controls generated JUnit and database query reports, and both passed the fixture-token output scan.

### Earlier verified baseline

[GitHub Actions run #47039784669](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47039784669)

That earlier run passed the standalone demo, 2 standalone regression tests, and 1 Optics project-runner API integration test. Its SQLite assertion was performed by the pytest harness, not by Optics Assert Query. The new run above is the evidence for the combined in-runner workflow.

---

## Contents

- [Maintainer handoff](docs/maintainer-handoff.md)
- [Maintainer integration and reproduction guide](docs/INTEGRATION-GUIDE.md)

- [The problem](#the-problem)
- [The centralized workflow](#the-centralized-workflow)
- [Architecture and diagrams](#architecture-and-diagrams)
- [Proof scenarios](#proof-scenarios)
- [Repository map](#repository-map)
- [How the combined proof works](#how-the-combined-proof-works)
- [Evidence and reproducibility](#evidence-and-reproducibility)
- [Security boundaries](#security-boundaries)
- [Current limitations](#current-limitations)
- [Upstream references](#upstream-references)
- [Contribution approach](#contribution-approach)

## The problem

Consider an order-processing application:

1. A test sends a create-order API request.
2. The API returns HTTP 201 and an order identifier.
3. The application processes the order asynchronously.
4. The API read model eventually reports the order as shipped.
5. The system-of-record database should contain the shipped order and exactly one shipment row.

An API-only assertion can pass at step 4 even if the shipment row was never persisted. A database-only assertion does not, by itself, prove which API action caused the record to appear.

The desired test should connect the action and both observations in one ordered execution.

## The centralized workflow

The working model is a single Optics project run that can combine:

- **Invoke API** — perform the action;
- **Assert Query** — wait for the system-of-record state;
- **Assert API** — wait for the API-facing state;
- **JUnit + database query report + API logs** — preserve the evidence.

The source adapters remain separate. Centralization means one project workflow, ordered execution, shared test verdict, and correlated evidence — not one generic transport for HTTP and SQL.

~~~mermaid
flowchart TD
    A([Start Optics project]) --> B[Invoke API: create order]
    B --> C[Extract order ID]
    C --> D[Assert Query: wait for order status]
    D --> E{Database says shipped?}
    E -- No / timeout --> X[Fail database assertion]
    E -- Yes --> F[Assert Query: shipment count = 1]
    F --> G{Exactly one shipment?}
    G -- No --> Y[Fail persistence assertion]
    G -- Yes --> H[Assert API: wait for API status]
    H --> I{API says shipped?}
    I -- No / timeout --> Z[Fail API assertion]
    I -- Yes --> J[Write JUnit and query evidence]
    X --> J
    Y --> J
    Z --> J
    J --> K([One project verdict])
~~~

## Architecture and diagrams

### 1. Sequence diagram

The test fixture introduces a controlled delay between the system-of-record database update and the API read-model update. That makes both polling paths observable.

~~~mermaid
sequenceDiagram
    autonumber
    participant T as Optics runner
    participant A as Order API
    participant D as SQLite database
    participant R as Reports

    T->>A: Invoke API — POST /orders
    A->>D: Insert pending order
    A-->>T: 201 + order_id
    loop Until database state matches
        T->>D: Assert Query — status
        D-->>T: pending → processing → shipped
    end
    T->>D: Assert Query — shipment count
    D-->>T: 1
    loop Until API read model matches
        T->>A: Assert API — GET /orders/{id}
        A-->>T: pending → shipped
    end
    T->>R: JUnit + db_queries.json + API logs
~~~

### 2. Component view

~~~mermaid
flowchart LR
    subgraph P[Project files]
      C[config.yaml]
      A[api.yaml]
      M[modules.csv]
      T[test_cases.csv]
    end
    subgraph O[One Optics run_project execution]
      F[API keywords]
      Q[Database keywords]
      S[Ordered runner and session]
      F --> S
      Q --> S
    end
    subgraph APP[Application]
      H[HTTP API]
      DB[SQL database]
    end
    subgraph OUT[Evidence outputs]
      J[JUnit]
      DQ[db_queries.json]
      L[API logs / HAR]
      E[Evidence manifest]
    end
    C --> S
    A --> F
    M --> S
    T --> S
    F --> H
    Q --> DB
    S --> J
    Q --> DQ
    F --> L
    S --> E
~~~

### 3. Evidence chain

~~~mermaid
flowchart TD
    A[Pin upstream source revisions] --> B[Build temporary combined checkout]
    B --> C[Run existing API and DB tests]
    C --> D[Run positive control]
    D --> E[Run negative control]
    E --> F[Capture JUnit, query JSON and logs]
    F --> G[Record source SHAs and merge details]
    G --> H[Upload immutable CI artifact]
    H --> I[Maintainer can inspect and reproduce]
~~~

For the detailed design, including assumptions and boundaries, see [docs/centralized-validation-design.md](docs/centralized-validation-design.md). The maintainer-facing contribution note is [docs/maintainer-handoff.md](docs/maintainer-handoff.md).

## Proof scenarios

### Positive control — expected to pass

- The API creates one order.
- The database order state changes from pending to processing to shipped.
- Exactly one shipment row is persisted.
- Optics Assert Query waits for the database state.
- Optics Assert API waits for the delayed API read model.
- All checks pass in one run_project execution.

### Negative control — expected to fail

- The API still reports the order as shipped.
- The fixture deliberately does not insert a shipment row.
- Assert API passes.
- Assert Query expects one shipment row and fails.
- The overall project run fails.

The negative control is as important as the positive control. It demonstrates that the database assertion catches a missing persistence operation that an API-only check would miss.

## Repository map

| Path | Purpose |
|---|---|
| .github/workflows/order-workflow-demo.yml | Earlier standalone and API-runner baseline |
| .github/workflows/centralized-api-db-validation.yml | Combined prototype integration CI |
| demo/order_processing_demo.py | Standalone local HTTP + SQLite order service |
| demo/test_order_processing.py | Standalone API/database regression tests |
| demo/test_optics_runner_integration.py | Earlier API-only Optics runner integration; SQLite check remains harness-level |
| demo/test_combined_optics_api_database.py | Combined Optics Assert API + Assert Query proof and negative control |
| demo/run_demo.py | Runs the standalone demonstration |
| demo/README.md | Standalone and runner-integration instructions |
| demo/EXECUTION-RESULTS.md | Previously observed baseline results and limitations |
| scripts/prepare_combined_optics.sh | Reconstructs pinned prototype sources in a temporary CI directory |
| docs/centralized-validation-design.md | Problem, architecture, flowcharts, security boundaries and scope |
| docs/evidence-ledger.md | Evidence provenance, acceptance criteria and reporting rules |
| docs/maintainer-handoff.md | Maintainer-facing summary, reproducibility details and review question |

## How the combined proof works

The CI workflow does not modify upstream repositories. It:

1. clones the API prototype at a pinned commit;
2. fetches the database implementation at a pinned commit;
3. attempts a temporary merge in the CI workspace;
4. resolves the observed core-file conflicts by preserving the newer API runner architecture and porting the database builder, session lifecycle, error codes and keyword registration;
5. installs the combined checkout with SQLAlchemy support;
6. runs the database unit test, API prototype integration test, and this repository's combined positive/negative proof;
7. uploads the raw evidence files even if a test fails.

### Pinned inputs

| Input | Revision |
|---|---|
| API data-step prototype — Margesh06/optics-framework | 033b3c559d3fb114ed3fcaff818279aa63825ec1 |
| Database implementation — 21prnv/optics-framework | ccf56930fc31c6581f59f77d2b09a4ad19cda2e7 |

The source revisions are pinned so a later upstream branch movement cannot silently change the experiment.

### Local preparation

The combined proof is intended to run in CI because it reconstructs two upstream branches. From a checkout of this branch, the preparation script can be run with:

~~~bash
bash scripts/prepare_combined_optics.sh
~~~

Then install the combined Optics checkout with its SQLAlchemy extra and run the targeted tests from that checkout:

~~~bash
python -m pip install -e ".[sqlalchemy]"
python -m pytest -q \
  tests/units/api/test_database.py \
  tests/integration/test_data_steps.py \
  /path/to/this/workspace/demo/test_combined_optics_api_database.py
~~~

The actual CI job is the authoritative reproducibility path. Local commands may require adjusting the workspace path.

## Evidence and reproducibility

A green check alone is not enough. The CI artifact is intended to preserve:

| Evidence file | Why it matters |
|---|---|
| source-revisions.json | Records exact source commits and combined revision |
| merge-base.txt | Identifies the common ancestor used |
| positive/evidence.json | Positive-control API and database observations |
| positive/junit_output.xml | Optics test-run report |
| positive/db_queries.json | Actual database assertion attempts and verdicts |
| negative-control/evidence.json | Confirms API success with a missing database write |
| negative-control/junit_output.xml | Project failure report |
| negative-control/db_queries.json | The failing database assertion and reason |
| combined-diff-stat.txt | Shows the temporary integration change scope |
| resolved-conflicts.txt | Records the manually reviewed compatibility conflicts |

The complete checklist is in [docs/evidence-ledger.md](docs/evidence-ledger.md). The latest CI proof is [run #47051659296](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47051659296), with [raw artifact #15693545135](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47051659296/artifacts/15693545135). It completed with 21 passing test cases, including the SQLite DELETE/DROP/CREATE/ALTER protection regression and a successful SELECT check. One non-fatal warning remains: asyncio_mode was not recognized by the installed pytest configuration.

### Previously verified evidence

- [Earlier successful Actions run](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47039784669)
- [Earlier uploaded baseline artifact](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47039784669/artifacts/15687067530)
- [Earlier personal workspace draft PR #3](https://github.com/ayush2459/API-and-database-testing-Mozark-/pull/3)

These links are explicitly baseline evidence. They are not evidence that the new combined proof has passed.

## Security boundaries

This proof is intentionally local and isolated:

- the demo HTTP server binds to loopback;
- SQLite is created in a temporary directory;
- SQL is fixed, test-authored SELECT logic;
- no public endpoint accepts arbitrary SQL;
- credentials are injected through CI environment variables;
- secrets are not written into committed fixture files;
- generated Optics output files are scanned for the fixture token.

This is not a production database-access architecture, a remote-caller security review, or a certification of the database PR's read-only transaction behavior. The current database implementation still requires independent security review, especially around write/DDL enforcement and transaction behavior across supported SQL engines.

## Current limitations

- The API prototype and database implementation are separate, unmerged upstream branches.
- The combined build is temporary and exists only in CI for validation.
- The two branches conflict in error handling, execution registration, builder construction, session lifecycle, live integration and the dependency lockfile.
- The temporary bridge preserves the API prototype's runner registration path, ports database support into its builder/session lifecycle, and leaves unrelated live and lockfile conflicts on the API side.
- The proof targets the local CSV/YAML project runner path.
- It does not establish support in optics live, MCP, optics serve, the SDK facade, optics generate, or a released Optics version.
- It does not claim that a new unified upstream implementation has been accepted or merged.
- Results must be updated only after inspecting the actual CI run and downloadable artifacts.

## Upstream references

| Reference | Relevance |
|---|---|
| [Optics Framework](https://github.com/mozarkai/optics-framework) | Upstream project |
| [Issue #1150 — one design for API and database checks](https://github.com/mozarkai/optics-framework/issues/1150) | Maintainer-led centralized data-step proposal and design decisions |
| [PR #752 — database checks](https://github.com/mozarkai/optics-framework/pull/752) | Separate database keyword implementation |
| [API data-step prototype](https://github.com/Margesh06/optics-framework/tree/prototype/data-steps) | Invoke API / Assert API prototype |
| [Earlier runner proof](https://github.com/ayush2459/API-and-database-testing-Mozark-/pull/3) | Our prior API-runner integration baseline |

## Contribution approach

The intended handoff to maintainers will be problem-led and evidence-backed:

1. Describe the concrete gap and its impact.
2. Align the proposal with issue #1150 rather than duplicating it.
3. Present the combined architecture and workflow.
4. Provide positive and negative test scenarios.
5. Link exact CI runs, raw JUnit output, database query reports and source revisions.
6. Clearly separate verified behavior from proposed behavior and remaining limitations.
7. Ask maintainers for direction before proposing any upstream code changes.

**No changes have been made to the upstream Optics repository.** This repository is an independent validation workspace.
