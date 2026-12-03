"""Exercise the order scenario through Optics' real project runner.

The API calls and Assert API keyword run in Optics. The SQLite assertion is
performed by this integration harness because the upstream Assert Query
implementation (#752) is still a separate, unmerged branch from the #1150
API data-step prototype. Do not describe this as an Optics Assert Query test.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from optics_framework.common import polling
from optics_framework.helper.execute import run_project

TOKEN = "demo-only-secret-token"

_CONFIG = """\
driver_sources:
  - selenium:
      enabled: false
      capabilities: {}
elements_sources:
  - selenium_find_element:
      enabled: false
      capabilities: {}
file_log: true
log_level: DEBUG
"""

_API = """\
api:
  collections:
    shop:
      name: Shop
      base_url: ${ENV:SHOP_API_URL}
      global_headers:
        Authorization: Bearer ${ENV:SHOP_CREDS}
      apis:
        create_order:
          name: Create order
          endpoint: /orders
          request:
            method: POST
            body: {sku: tee}
          expected_result:
            expected_status: 201
            extract:
              order_id: $.id
        order:
          name: Read order
          endpoint: /orders/${order_id}
          request:
            method: GET
"""

class _Server(ThreadingHTTPServer):
    db_path: str
    transitions: list[str]
    post_count: int
    reads: list[str]
    authorization: list[str | None]


class _Shop(BaseHTTPRequestHandler):
    server: _Server

    def _reply(self, status: int, answer: dict) -> None:
        body = json.dumps(answer).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        self.server.post_count += 1
        self.server.authorization.append(self.headers.get("Authorization"))
        now = time.time()
        order_id = "ORD-1001"
        with sqlite3.connect(self.server.db_path) as db:
            db.execute(
                "INSERT INTO orders(order_id, status, updated_at) VALUES (?, ?, ?)",
                (order_id, "pending", now),
            )
        self._reply(201, {"id": order_id, "status": "pending"})

        def process() -> None:
            for status in ("processing", "shipped"):
                time.sleep(0.18)
                changed = time.time()
                with sqlite3.connect(self.server.db_path) as db:
                    db.execute(
                        "UPDATE orders SET status = ?, updated_at = ? WHERE order_id = ?",
                        (status, changed, order_id),
                    )
                    if status == "shipped":
                        db.execute(
                            "INSERT INTO shipments(order_id, created_at) VALUES (?, ?)",
                            (order_id, changed),
                        )
                self.server.transitions.append(status)

        threading.Thread(target=process, daemon=True).start()

    def do_GET(self) -> None:
        self.server.authorization.append(self.headers.get("Authorization"))
        order_id = self.path.rsplit("/", 1)[-1]
        with sqlite3.connect(self.server.db_path) as db:
            row = db.execute(
                "SELECT status FROM orders WHERE order_id = ?", (order_id,)
            ).fetchone()
        if row is None:
            self._reply(404, {"error": "order_not_found"})
            return
        status = row[0]
        self.server.reads.append(status)
        self._reply(200, {"id": order_id, "status": status})

    def log_message(self, *_args) -> None:
        return


@pytest.fixture
def shop(tmp_path, monkeypatch):
    db_path = str(tmp_path / "application.sqlite3")
    with sqlite3.connect(db_path) as db:
        db.executescript("""
            CREATE TABLE orders (
                order_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE shipments (
                shipment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL UNIQUE,
                created_at REAL NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(order_id)
            );
        """)

    server = _Server(("127.0.0.1", 0), _Shop)
    server.db_path = db_path
    server.transitions, server.reads, server.authorization = [], [], []
    server.post_count = 0
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setattr(polling, "POLL_INTERVAL_S", 0.05)
    monkeypatch.setenv("SHOP_API_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("SHOP_CREDS", TOKEN)
    yield server
    server.shutdown()
    server.server_close()
    thread.join(timeout=2)


def test_order_api_runs_in_optics_and_database_state_is_verified(tmp_path, shop):
    (tmp_path / "test_cases").mkdir()
    (tmp_path / "modules").mkdir()
    (tmp_path / "config.yaml").write_text(_CONFIG)
    (tmp_path / "api.yaml").write_text(_API)
    (tmp_path / "modules" / "modules.csv").write_text(
        "module_name,module_step,param_1,param_2,param_3,param_4\n"
        "Order Ships,Invoke API,shop.create_order,,,\n"
        "Order Ships,Assert API,shop.order,$.status,shipped,timeout=10\n"
    )
    (tmp_path / "test_cases" / "test_cases.csv").write_text(
        "test_case,test_step\nOrder ships,Order Ships\n"
    )

    passed = run_project(str(tmp_path), use_printer=False)
    junit_path = tmp_path / "execution_output" / "junit_output.xml"
    assert junit_path.is_file(), "Optics did not produce its JUnit report"

    with sqlite3.connect(shop.db_path) as db:
        order = db.execute(
            "SELECT status FROM orders WHERE order_id = 'ORD-1001'"
        ).fetchone()
        shipment_count = db.execute(
            "SELECT COUNT(*) FROM shipments WHERE order_id = 'ORD-1001'"
        ).fetchone()[0]

    api_ok = passed is True
    database_ok = order == ("shipped",) and shipment_count == 1
    result = {
        "scenario": "order-api-to-persisted-shipment",
        "runner": {
            "name": "Optics run_project",
            "prototype": "Margesh06/optics-framework@prototype/data-steps",
            "passed": api_ok,
            "junit_report": str(junit_path.name),
        },
        "database_verification": {
            "performed_by": "integration harness (SQLite)",
            "order_status": order[0] if order else None,
            "shipment_rows": shipment_count,
            "passed": database_ok,
        },
        "observed_api_statuses": shop.reads,
        "background_transitions": shop.transitions,
        "create_order_requests": shop.post_count,
        "overall": "PASS" if api_ok and database_ok else "FAIL",
    }
    report_path = Path(os.environ.get(
        "OPTICS_DEMO_REPORT_PATH",
        str(Path(__file__).parent / "artifacts" / "optics-runner-order-workflow.json"),
    ))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, indent=2))
    execution_files = [
        path for path in (tmp_path / "execution_output").rglob("*") if path.is_file()
    ]
    leaked_files = [
        path.name for path in execution_files
        if TOKEN in path.read_text(errors="replace")
    ]

    assert not leaked_files, f"Demo token leaked into Optics output files: {leaked_files}"
    assert api_ok, "Optics project runner failed; inspect its JUnit report"
    assert database_ok, "API passed but the persisted shipment state is incorrect"
    assert shop.post_count == 1, "Create-order POST must not be repeated"
    assert shop.transitions == ["processing", "shipped"]
    assert all(value == f"Bearer {TOKEN}" for value in shop.authorization)
    assert TOKEN not in report_path.read_text()
