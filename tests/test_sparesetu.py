"""End-to-end unit and HTTP API tests for SpareSetu."""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db
import matcher
import app_server as server


class TestSpareSetu(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test.db")
        db.init_db(self.db_path, seed=True)
        self._orig_db = db.DB_PATH
        db.DB_PATH = self.db_path
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.SpareSetuHandler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        db.DB_PATH = self._orig_db
        self.tmp_dir.cleanup()

    def _get(self, path):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{self.port}{path}") as r:
            return json.loads(r.read().decode("utf-8"))

    def _post(self, path, payload):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with opener.open(req) as r:
            return json.loads(r.read().decode("utf-8"))

    def test_messy_parser_whatsapp_and_csv(self):
        raw = "SKF 6205 brg - 4 nos - Rs 420\n24v pnp prox sensor Omron, qty 2, ₹1150"
        parsed = matcher.parse_messy_inventory(raw)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["part_code"], "6205")
        self.assertEqual(parsed[0]["quantity"], 4)
        self.assertEqual(parsed[0]["price_inr"], 420)
        self.assertEqual(parsed[0]["category"], "Bearing")
        self.assertEqual(parsed[1]["category"], "Sensor")

        csv_raw = "part,qty,price\nFenner B-52 vb,5,340\n"
        parsed_csv = matcher.parse_messy_inventory(csv_raw)
        self.assertEqual(len(parsed_csv), 1)
        self.assertEqual(parsed_csv[0]["part_code"], "B-52")
        self.assertEqual(parsed_csv[0]["quantity"], 5)

        headerless = matcher.parse_messy_inventory("6205 bearing, 4, 420")
        self.assertEqual(headerless[0]["quantity"], 4)
        self.assertEqual(headerless[0]["price_inr"], 420)

    def test_end_to_end_api_flow(self):
        health = self._get("/api/health")
        self.assertTrue(health["ok"])

        # Verify Vercel rewrite query-path routing & CORS preflight
        rewritten_health = self._get("/api/index.py?__path=/api/health")
        self.assertTrue(rewritten_health["ok"])

        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        opt_req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/search", method="OPTIONS")
        with opener.open(opt_req) as opt_res:
            self.assertEqual(opt_res.status, 204)
            self.assertEqual(opt_res.headers.get("Access-Control-Allow-Origin"), "*")

        # Dimension alias search: 25x52x15 should match SKF 6205-2Z
        res = self._get("/api/search?q=25x52x15&zone=Hingna+MIDC")
        self.assertGreater(len(res["results"]), 0)
        top = res["results"][0]
        self.assertIn("6205", top["part_code"])

        # Register a new shopkeeper and list a part on their shelf
        new_shop = self._post("/api/suppliers", {
            "name": "Balaji Bearing House",
            "zone": "Hingna MIDC",
            "phone": "+91-98230-12345",
        })
        self.assertTrue(new_shop["ok"])
        sid = new_shop["supplier_id"]
        self._post("/api/import-stock", {
            "supplier_id": sid,
            "raw_text": "Water pump seal 2 nos Rs 300",
            "fulfillment_mode": "Buy",
        })
        shelf = self._get(f"/api/supplier-parts?supplier_id={sid}")
        self.assertEqual(len(shelf["parts"]), 1)
        pid = shelf["parts"][0]["id"]
        self._post("/api/parts/update", {"part_id": pid, "quantity": 9, "price_inr": 350})
        shelf2 = self._get(f"/api/supplier-parts?supplier_id={sid}")
        self.assertEqual(shelf2["parts"][0]["quantity"], 9)
        self.assertEqual(shelf2["parts"][0]["price_inr"], 350)

        # Broadcast -> Shopkeeper Reply -> Factory Accept Offer
        b_out = self._post("/api/requests", {
            "requester_factory": "Test Plant",
            "requester_zone": "Hingna MIDC",
            "part_query": "24V Relay",
            "part_id": None,
            "supplier_id": None,
            "mode": "Urgent Broadcast",
            "eta_minutes": 15,
        })
        b_id = b_out["request_id"]
        rep_out = self._post("/api/broadcast/reply", {
            "request_id": b_id,
            "supplier_name": "Vidarbha Bearing & Mill Stores",
            "zone": "Hingna MIDC",
            "phone": "+91-98230-11401",
            "offer_mode": "Buy",
            "price_inr": 520,
            "eta_minutes": 14,
            "note": "Ready",
        })
        self._post("/api/broadcast/accept", {"request_id": b_id, "reply_id": rep_out["reply_id"]})

        # Register & import messy stock into existing supplier 1
        imp = self._post("/api/import-stock", {
            "supplier_id": 1,
            "raw_text": "FAG 6204 brg 3 nos Rs 390",
            "fulfillment_mode": "Buy",
        })
        self.assertEqual(imp["inserted"], 1)

        # Night shift search should mark dealer shops as closed and peer factories as open
        night_res = self._get("/api/search?q=6205&zone=Hingna+MIDC&night=1")
        self.assertTrue(any(not r["is_open_now"] for r in night_res["results"]))
        self.assertTrue(any(r["is_open_now"] and r["supplier_type"] == "Peer Factory" for r in night_res["results"]))

        # Reserve with delivery option, verify photo, and mark delivered
        req_out = self._post("/api/requests", {
            "requester_factory": "Test Plant Hingna",
            "requester_zone": "Hingna MIDC",
            "part_query": top["part_name"],
            "part_id": top["id"],
            "supplier_id": top["supplier_id"],
            "mode": top["fulfillment_mode"],
            "delivery_option": "Bike Boy Pickup",
            "delivery_fee_inr": 0,
            "eta_minutes": 8,
            "unit_price_inr": top["price_inr"],
        })
        self.assertTrue(req_out["ok"])
        req_id = req_out["request_id"]

        self._post("/api/requests/photo-verify", {"request_id": req_id})
        self._post("/api/requests/status", {"request_id": req_id, "status": "Delivered"})
        dash = self._get("/api/dashboard")
        self.assertEqual(dash["metrics"]["delivered_count"], 2)
        self.assertGreater(dash["metrics"]["downtime_saved_inr"], 0)
        self.assertEqual(dash["requests"][0]["photo_verified"], 1)
        self.assertTrue(dash["requests"][0]["gate_pass_code"].startswith("SS-NAG-"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
