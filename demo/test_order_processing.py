import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from order_processing_demo import connect, create_server


class OrderProcessingWorkflowTest(unittest.TestCase):
    def test_api_status_and_database_row_converge(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "orders.sqlite3")
            server = create_server(db_path, transition_delay=0.05)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                request = Request(base + "/orders", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
                with urlopen(request, timeout=2) as response:
                    self.assertEqual(response.status, 201)
                    created = json.loads(response.read())
                self.assertEqual(created["status"], "pending")
                order_id = created["order_id"]

                deadline = time.monotonic() + 3
                api_status = None
                shipment_count = 0
                while time.monotonic() < deadline:
                    with urlopen(base + "/orders/" + order_id, timeout=2) as response:
                        api_status = json.loads(response.read())["status"]
                    with connect(db_path) as db:
                        shipment_count = db.execute(
                            "SELECT COUNT(*) FROM shipments WHERE order_id = ?", (order_id,)
                        ).fetchone()[0]
                    if api_status == "shipped" and shipment_count == 1:
                        break
                    time.sleep(0.02)

                self.assertEqual(api_status, "shipped")
                self.assertEqual(shipment_count, 1)
                with connect(db_path) as db:
                    order_count = db.execute(
                        "SELECT COUNT(*) FROM orders WHERE order_id = ?", (order_id,)
                    ).fetchone()[0]
                self.assertEqual(order_count, 1)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)

    def test_unknown_order_returns_404(self):
        with tempfile.TemporaryDirectory() as directory:
            server = create_server(str(Path(directory) / "orders.sqlite3"))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with self.assertRaises(HTTPError) as error:
                    urlopen(f"http://127.0.0.1:{server.server_port}/orders/missing", timeout=2)
                self.assertEqual(error.exception.code, 404)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
