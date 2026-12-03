"""Real combined-runner proof: Optics executes API and SQL assertions in one project."""

from __future__ import annotations

import csv
import json
import os
import shutil
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from optics_framework.api import database as database_keywords
from optics_framework.common import polling
from optics_framework.helper.execute import run_project

TOKEN = "combined-proof-test-token"
CONFIG = """\
driver_sources:
  - selenium:
      enabled: false
      capabilities: {}
elements_sources:
  - selenium_find_element:
      enabled: false
      capabilities: {}
databases:
  - sqlalchemy:
      enabled: true
      url: ${APP_DB_URL}
file_log: true
log_level: DEBUG
"""
API = """\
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
    persist_shipment: bool
    transitions: list[str]
    api_reads: list[str]
    authorization: list[str | None]
    post_count: int


class _Shop(BaseHTTPRequestHandler):
    server: _Server

    def _reply(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        self.server.post_count += 1
        self.server.authorization.append(self.headers.get("Authorization"))
        order_id = "ORD-9001"
        with sqlite3.connect(self.server.db_path) as db:
            db.execute(
                "INSERT INTO orders(order_id, status, api_status, updated_at) "
                "VALUES (?, ?, ?, ?)",
                (order_id, "pending", "pending", time.time()),
            )
        self._reply(201, {"id": order_id, "status": "pending"})

        def process_order() -> None:
            time.sleep(0.12)
            with sqlite3.connect(self.server.db_path) as db:
                db.execute(
                    "UPDATE orders SET status = ?, updated_at = ? WHERE order_id = ?",
                    ("processing", time.time(), order_id),
                )
            self.server.transitions.append("processing")

            time.sleep(0.12)
            with sqlite3.connect(self.server.db_path) as db:
                db.execute(
                    "UPDATE orders SET status = ?, updated_at = ? WHERE order_id = ?",
                    ("shipped", time.time(), order_id),
                )
                if self.server.persist_shipment:
                    db.execute(
                        "INSERT INTO shipments(order_id, created_at) VALUES (?, ?)",
                        (order_id, time.time()),
                    )
            self.server.transitions.append("shipped")

            # Simulate a lagging API read model: the system of record is updated
            # before the API projection exposes the final status.
            time.sleep(0.38)
            with sqlite3.connect(self.server.db_path) as db:
                db.execute(
                    "UPDATE orders SET api_status = ?, updated_at = ? WHERE order_id = ?",
                    ("shipped", time.time(), order_id),
                )

        threading.Thread(target=process_order, daemon=True).start()

    def do_GET(self) -> None:
        self.server.authorization.append(self.headers.get("Authorization"))
        order_id = self.path.rsplit("/", 1)[-1]
        with sqlite3.connect(self.server.db_path) as db:
            row = db.execute(
                "SELECT api_status FROM orders WHERE order_id = ?", (order_id,)
            ).fetchone()
        if row is None:
            self._reply(404, {"error": "order_not_found"})
            return
        self.server.api_reads.append(row[0])
        self._reply(200, {"id": order_id, "status": row[0]})

    def log_message(self, *_args) -> None:
        return


@pytest.fixture
def shop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_path = tmp_path / "application.sqlite3"
    with sqlite3.connect(db_path) as db:
        db.executescript(
            """
            CREATE TABLE orders (
                order_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                api_status TEXT NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE shipments (
                shipment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL UNIQUE,
                created_at REAL NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(order_id)
            );
            """
        )

    server = _Server(("127.0.0.1", 0), _Shop)
    server.db_path = str(db_path)
    server.persist_shipment = True
    server.transitions, server.api_reads, server.authorization = [], [], []
    server.post_count = 0
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    monkeypatch.setattr(polling, "POLL_INTERVAL_S", 0.05)
    monkeypatch.setattr(database_keywords, "POLL_INTERVAL_S", 0.05)
    monkeypatch.setenv("SHOP_API_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("SHOP_CREDS", TOKEN)
    monkeypatch.setenv("APP_DB_URL", f"sqlite:///{db_path}")

    yield server

    server.shutdown()
    server.server_close()
    thread.join(timeout=2)


def _write_project(project: Path, steps: list[list[str]]) -> None:
    (project / "modules").mkdir()
    (project / "test_cases").mkdir()
    (project / "config.yaml").write_text(CONFIG, encoding="utf-8")
    (project / "api.yaml").write_text(API, encoding="utf-8")

    with (project / "modules" / "modules.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["module_name", "module_step", "param_1", "param_2", "param_3", "param_4"])
        for step in steps:
            writer.writerow(["Order lifecycle", *step])

    (project / "test_cases" / "test_cases.csv").write_text(
        "test_case,test_step\nOrder lifecycle,Order lifecycle\n", encoding="utf-8"
    )


def _capture(project: Path, label: str, result: dict) -> None:
    artifact_root = Path(os.environ.get(
        "CENTRALIZED_EVIDENCE_DIR",
        str(Path(__file__).parent / "artifacts" / "combined"),
    ))
    target = artifact_root / label
    target.mkdir(parents=True, exist_ok=True)
    output = project / "execution_output"
    copied = []
    for name in ("junit_output.xml", "db_queries.json", "api_details.log", "api_details.har", "internal_logs.log"):
        source = output / name
        if source.is_file():
            shutil.copy2(source, target / name)
            copied.append(name)
    result["captured_files"] = copied
    (target / "evidence.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


def _read_db(path: str) -> tuple[str | None, int]:
    with sqlite3.connect(path) as db:
        row = db.execute(
            "SELECT status FROM orders WHERE order_id = 'ORD-9001'"
        ).fetchone()
        count = db.execute(
            "SELECT COUNT(*) FROM shipments WHERE order_id = 'ORD-9001'"
        ).fetchone()[0]
    return (row[0] if row else None), count


def test_api_and_database_assertions_pass_in_one_optics_project(tmp_path, shop):
    _write_project(tmp_path, [
        ["Invoke API", "shop.create_order"],
        ["Assert Query", "SELECT status FROM orders WHERE order_id = '${order_id}'", "shipped", "timeout=10"],
        ["Assert Query", "SELECT COUNT(*) FROM shipments WHERE order_id = '${order_id}'", "1", "timeout=10"],
        ["Assert API", "shop.order", "$.status", "shipped", "timeout=10"],
    ])

    passed = run_project(str(tmp_path), use_printer=False)
    output = tmp_path / "execution_output"
    junit = output / "junit_output.xml"
    query_report = output / "db_queries.json"
    assert junit.is_file(), "Optics did not generate the JUnit report"
    assert query_report.is_file(), "Database keywords did not generate db_queries.json"
    junit_text = junit.read_text(encoding="utf-8")
    assert 'name="Assert API" status="PASS"' in junit_text
    assert junit_text.count('name="Assert Query" status="PASS"') == 2

    report = json.loads(query_report.read_text(encoding="utf-8"))
    status, shipment_count = _read_db(shop.db_path)
    output_files = [p for p in output.rglob("*") if p.is_file()]
    leaked = [p.name for p in output_files if TOKEN in p.read_text(errors="replace")]

    evidence = {
        "scenario": "single-project-api-to-database-order-validation",
        "result": "PASS" if passed and status == "shipped" and shipment_count == 1 else "FAIL",
        "runner": {"entry_point": "optics_framework.helper.execute.run_project", "passed": passed},
        "api": {
            "create_requests": shop.post_count,
            "observed_statuses": shop.api_reads,
            "background_transitions": shop.transitions,
            "reached_shipped": "shipped" in shop.api_reads,
        },
        "database": {
            "final_order_status": status,
            "shipment_rows": shipment_count,
            "query_report_summary": report.get("summary"),
            "query_attempts": [item.get("attempts") for item in report.get("queries", [])],
        },
        "secrets": {"token_absent_from_optics_output": not leaked},
        "report_files": {"junit_generated": junit.is_file(), "db_queries_generated": query_report.is_file()},
        "junit_keyword_checks": {"assert_api_pass": 'name="Assert API" status="PASS"' in junit_text, "assert_query_pass_count": junit_text.count('name="Assert Query" status="PASS"')},
        "source_revisions": {
            "api_prototype": "Margesh06/optics-framework@033b3c559d3fb114ed3fcaff818279aa63825ec1",
            "database_pr": "21prnv/optics-framework@ccf56930fc31c6581f59f77d2b09a4ad19cda2e7",
            "sqlite_readonly_guard": "CI-only PRAGMA query_only patch applied by scripts/prepare_combined_optics.sh",
        },
    }
    _capture(tmp_path, "positive", evidence)

    assert passed is True
    assert status == "shipped"
    assert shipment_count == 1
    assert shop.post_count == 1
    assert shop.transitions == ["processing", "shipped"]
    assert "pending" in shop.api_reads and "shipped" in shop.api_reads
    assert report["summary"]["pass"] == 2
    assert len(report["queries"]) == 2
    assert all(item["status"] == "pass" for item in report["queries"])
    assert report["queries"][0]["attempts"] > 1
    assert not leaked


def test_database_assertion_catches_missing_write_after_api_passes(tmp_path, shop):
    shop.persist_shipment = False
    _write_project(tmp_path, [
        ["Invoke API", "shop.create_order"],
        ["Assert API", "shop.order", "$.status", "shipped", "timeout=10"],
        ["Assert Query", "SELECT COUNT(*) FROM shipments WHERE order_id = '${order_id}'", "1", "timeout=0"],
    ])

    passed = run_project(str(tmp_path), use_printer=False)
    output = tmp_path / "execution_output"
    junit = output / "junit_output.xml"
    query_report = output / "db_queries.json"
    assert junit.is_file()
    assert query_report.is_file()
    junit_text = junit.read_text(encoding="utf-8")
    assert 'name="Assert API" status="PASS"' in junit_text
    assert 'name="Assert Query" status="FAIL"' in junit_text

    report = json.loads(query_report.read_text(encoding="utf-8"))
    status, shipment_count = _read_db(shop.db_path)
    output_files = [p for p in output.rglob("*") if p.is_file()]
    leaked = [p.name for p in output_files if TOKEN in p.read_text(errors="replace")]
    evidence = {
        "scenario": "negative-control-api-success-database-write-missing",
        "result": "EXPECTED_FAILURE" if not passed and "shipped" in shop.api_reads and shipment_count == 0 else "UNEXPECTED",
        "api": {
            "create_requests": shop.post_count,
            "observed_statuses": shop.api_reads,
            "reached_shipped": "shipped" in shop.api_reads,
        },
        "database": {
            "final_order_status": status,
            "shipment_rows": shipment_count,
            "query_report_summary": report.get("summary"),
            "query_results": report.get("queries"),
        },
        "expected_behavior": "API assertion passes; database assertion fails because the shipment row is absent",
        "junit_keyword_checks": {"assert_api_pass": 'name="Assert API" status="PASS"' in junit_text, "assert_query_fail": 'name="Assert Query" status="FAIL"' in junit_text},
        "secrets": {"token_absent_from_optics_output": not leaked},
        "source_revisions": {
            "api_prototype": "Margesh06/optics-framework@033b3c559d3fb114ed3fcaff818279aa63825ec1",
            "database_pr": "21prnv/optics-framework@ccf56930fc31c6581f59f77d2b09a4ad19cda2e7",
            "sqlite_readonly_guard": "CI-only PRAGMA query_only patch applied by scripts/prepare_combined_optics.sh",
        },
    }
    _capture(tmp_path, "negative-control", evidence)

    assert passed is False
    assert "shipped" in shop.api_reads, "The API assertion did not reach its passing state"
    assert status == "shipped"
    assert shipment_count == 0
    assert report["summary"]["fail"] == 1
    assert report["queries"][-1]["status"] == "fail"
    assert report["queries"][-1]["attempts"] == 1
    assert not leaked
