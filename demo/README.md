# Real-time API + database workflow demo

This is an isolated, executable proof of concept in the personal contribution workspace. It is **not** part of Optics Framework and does not claim to implement the proposed Optics YAML/CSV syntax.

## What it demonstrates

1. A client creates an order through `POST /orders`.
2. The API initially returns `pending`.
3. A background worker advances the order through `processing` to `shipped`.
4. A test polls the API and independently queries SQLite.
5. The workflow passes only when the API reports `shipped` **and** exactly one shipment row exists.

The app uses only the Python standard library and a temporary SQLite database.

## Run locally

From the repository root, with Python 3.10+:

```bash
python demo/run_demo.py
python -m unittest discover -s demo -p 'test_*.py' -v
```

The demo prints a JSON execution report with elapsed-time observations. The exact timings vary by machine and are not performance benchmarks.

## Boundaries

- Local loopback HTTP server only; no external service or credentials.
- SQL is fixed in the demo; no arbitrary SQL endpoint is exposed.
- Temporary database is removed after execution.
- This demonstrates the workflow concept, not production-grade database isolation, security, or Optics integration.
