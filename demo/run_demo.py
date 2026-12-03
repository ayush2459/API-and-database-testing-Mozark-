"""Run the sample order workflow and print a compact execution timeline."""
import json
import tempfile
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen

from order_processing_demo import connect, create_server


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        db_path = str(Path(directory) / "orders.sqlite3")
        server = create_server(db_path, transition_delay=0.35)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        started = time.monotonic()
        events = []

        def record(step: str, result: str) -> None:
            events.append({"elapsed_ms": round((time.monotonic() - started) * 1000), "step": step, "result": result})

        try:
            request = Request(base + "/orders", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
            with urlopen(request, timeout=3) as response:
                created = json.loads(response.read())
            order_id = created["order_id"]
            record("POST /orders", f"HTTP 201; status={created['status']}")

            deadline = time.monotonic() + 5
            last_status = None
            shipment_count = 0
            while time.monotonic() < deadline:
                with urlopen(base + "/orders/" + order_id, timeout=3) as response:
                    current = json.loads(response.read())["status"]
                if current != last_status:
                    record("GET /orders/{id}", f"HTTP 200; status={current}")
                    last_status = current
                with connect(db_path) as db:
                    shipment_count = db.execute(
                        "SELECT COUNT(*) FROM shipments WHERE order_id = ?", (order_id,)
                    ).fetchone()[0]
                if current == "shipped" and shipment_count == 1:
                    record("SELECT shipments WHERE order_id = ?", f"rows={shipment_count}")
                    break
                time.sleep(0.025)

            passed = last_status == "shipped" and shipment_count == 1
            report = {
                "demo": "real-time-api-database-order-workflow",
                "order_id": order_id,
                "checks": {
                    "api_reached_shipped": last_status == "shipped",
                    "database_has_exactly_one_shipment": shipment_count == 1,
                },
                "result": "PASS" if passed else "FAIL",
                "timeline": events,
            }
            print(json.dumps(report, indent=2))
            if not passed:
                raise SystemExit("Workflow did not converge before timeout")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    main()
