# Real-time API + database workflow demo

This is an isolated proof of concept in the personal contribution workspace. It demonstrates the workflow idea and now includes an integration test that exercises the API portion through the Optics project runner.

## Two levels of execution

### 1. Standalone demo

1. A client creates an order through `POST /orders`.
2. The API initially returns `pending`.
3. A background worker advances the order through `processing` to `shipped`.
4. A test polls the API and independently queries SQLite.
5. The workflow passes only when the API reports `shipped` and exactly one shipment row exists.

Run from the repository root with Python 3.10+:

```bash
python demo/run_demo.py
python -m unittest discover -s demo -p 'test_*.py' -v
```

### 2. Optics project-runner integration

`test_optics_runner_integration.py` writes a real Optics project layout at runtime (`config.yaml`, `api.yaml`, `modules/modules.csv`, and `test_cases/test_cases.csv`). It then calls Optics' `run_project` and verifies the generated JUnit report. The API steps use `Invoke API` and `Assert API` from the maintainer's prototype branch:

`Margesh06/optics-framework@prototype/data-steps`

GitHub Actions checks out that exact branch, installs it, runs the integration test, and uploads a combined JSON evidence artifact.

**Important database boundary:** the Optics runner currently executes the API steps. The SQLite shipment assertion is performed by the integration test harness, not by Optics' `Assert Query` keyword. The `Assert Query` implementation is in separate, unmerged PR #752 and is not present in the #1150 data-steps prototype branch. We are not claiming a unified in-runner API + database keyword/report yet.

## Boundaries

- Local loopback HTTP server only; temporary SQLite database; no production service.
- SQL is fixed in the test; no arbitrary SQL endpoint is exposed.
- The demo uses a prototype branch, not the current Optics main branch or a released version.
- This is a companion integration fixture, not an Optics feature or production security certification.
