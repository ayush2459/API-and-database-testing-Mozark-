# Executable API + database workflow demonstrations

This directory contains three distinct levels of evidence. Keep their claims separate.

## 1. Standalone HTTP + SQLite proof

Run from the repository root:

~~~bash
python demo/run_demo.py
python -m unittest discover -s demo -p 'test_order_processing.py' -v
~~~

The standalone service creates an order, advances it through pending, processing and shipped, and verifies the persisted shipment row. It uses only the Python standard library.

## 2. Earlier Optics API-runner integration

The earlier test in test_optics_runner_integration.py creates a real Optics project layout and calls Optics run_project. Invoke API and Assert API execute inside Optics. The test harness independently checks the SQLite state.

**Boundary:** This earlier test does not execute Optics Assert Query. It is an API-runner integration plus harness-level database verification.

Its successful CI baseline is [run #47039784669](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47039784669).

## 3. Combined Optics API + database proof

The test in test_combined_optics_api_database.py executes these steps in one Optics project run. This combined proof passed in [GitHub Actions run #47042285273](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47042285273), with 16 tests passed. The [raw evidence artifact](https://github.com/ayush2459/API-and-database-testing-Mozark-/actions/runs/47042285273/artifacts/15687774372) includes JUnit and db_queries.json for both controls:

1. Invoke API creates an order.
2. Assert Query waits for the system-of-record order status to become shipped.
3. Assert Query checks that exactly one shipment row exists.
4. Assert API waits for the API-facing read model to report shipped.

The fixture delays the API read model after the database update so both polling paths are exercised.

### Positive control

The shipment row is written. Both database assertions and the API assertion pass. The observed database query attempts were 5 for the order status and 1 for the shipment count.

### Negative control

The API read model still reaches shipped, but the fixture deliberately omits the shipment row. Assert API passes and Assert Query fails with E1003. JUnit records both keyword outcomes. The overall project fails as expected.

This control demonstrates why an API-only success is not sufficient.

### Run it through the pinned integration workflow

~~~bash
bash scripts/prepare_combined_optics.sh
~~~

The script reconstructs the pinned API and database source revisions in /tmp/optics-combined. Install the combined checkout with SQLAlchemy support, then run the targeted tests from that checkout:

~~~bash
python -m pip install -e ".[sqlalchemy]"
python -m pytest -q \
  tests/units/api/test_database.py \
  tests/integration/test_data_steps.py \
  /path/to/workspace/demo/test_combined_optics_api_database.py
~~~

The GitHub Actions workflow performs this preparation automatically and uploads raw artifacts even when tests fail.

For the full prerequisites, exact reproduction commands, expected control outcomes, upstream adoption sequence, and security checklist, see the [Maintainer Integration Guide](../docs/INTEGRATION-GUIDE.md).

## Evidence and scope

The combined proof is verified for the pinned source revisions and the named CI run. Required files, provenance and acceptance criteria are listed in [../docs/evidence-ledger.md](../docs/evidence-ledger.md).

The test uses a loopback HTTP server, a temporary SQLite database, fixed SELECT statements, and CI environment variables for secrets. It is not a production deployment or a remote database-access implementation.
