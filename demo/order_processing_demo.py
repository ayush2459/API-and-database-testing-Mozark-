"""Tiny standard-library demo of an API workflow backed by SQLite.

This is an isolated proof of concept, not production code or an Optics plugin.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


def connect(db_path: str) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path, timeout=5)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(db_path: str) -> None:
    with connect(db_path) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS shipments (
                shipment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL UNIQUE,
                created_at REAL NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(order_id)
            );
        """)


def create_server(db_path: str, transition_delay: float = 0.15) -> ThreadingHTTPServer:
    initialize_database(db_path)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_: Any) -> None:
            return  # Keep demo output deterministic and free of noisy request logs.

        def send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            if self.path != "/orders":
                self.send_json(404, {"error": "not_found"})
                return
            now = time.time()
            order_id = f"ORD-{int(now * 1000)}"
            with connect(db_path) as db:
                db.execute(
                    "INSERT INTO orders(order_id, status, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    (order_id, "pending", now, now),
                )
            self.send_json(201, {"order_id": order_id, "status": "pending"})

            def process_order() -> None:
                for status in ("processing", "shipped"):
                    time.sleep(transition_delay)
                    changed = time.time()
                    with connect(db_path) as db:
                        db.execute(
                            "UPDATE orders SET status = ?, updated_at = ? WHERE order_id = ?",
                            (status, changed, order_id),
                        )
                        if status == "shipped":
                            db.execute(
                                "INSERT INTO shipments(order_id, created_at) VALUES (?, ?)",
                                (order_id, changed),
                            )

            threading.Thread(target=process_order, daemon=True).start()

        def do_GET(self) -> None:
            if not self.path.startswith("/orders/"):
                self.send_json(404, {"error": "not_found"})
                return
            order_id = self.path.rsplit("/", 1)[-1]
            with connect(db_path) as db:
                order = db.execute(
                    "SELECT order_id, status FROM orders WHERE order_id = ?", (order_id,)
                ).fetchone()
            if order is None:
                self.send_json(404, {"error": "order_not_found"})
                return
            self.send_json(200, dict(order))

    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)
