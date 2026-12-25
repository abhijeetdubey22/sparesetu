"""End-to-end unit and HTTP API tests for SpareSetu."""
import base64
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import timedelta
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app_server as server
import db
import matcher

# Valid 1x1 PNG pixel (67 bytes)
VALID_PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
VALID_PNG_DATA_URL = "data:image/png;base64," + base64.b64encode(VALID_PNG_BYTES).decode("ascii")


class TestSpareSetu(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test.db")
        db.init_db(self.db_path, seed=True)
        self._orig_db = db.DB_PATH
        db.DB_PATH = self.db_path
        server._DB_READY = True
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.SpareSetuHandler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        db.DB_PATH = self._orig_db
        self.tmp_dir.cleanup()

    def _raw_request(self, path, method="GET", payload=None, raw_bytes=None):
        data = raw_bytes
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with self.opener.open(req) as r:
                ctype = r.headers.get("Content-Type", "")
                body = r.read()
                if "application/json" in ctype and body:
                    return r.status, json.loads(body.decode("utf-8")), r.headers
                return r.status, body, r.headers
        except urllib.error.HTTPError as e:
            body = e.read()
            try:
                return e.code, json.loads(body.decode("utf-8")), e.headers
            except Exception:
                return e.code, body, e.headers

    def _get(self, path):
        status, data, _ = self._raw_request(path, "GET")
        self.assertEqual(status, 200, f"GET {path} failed: {status} {data}")
        return data

    def _post(self, path, payload):
        status, data, _ = self._raw_request(path, "POST", payload=payload)
        self.assertEqual(status, 200, f"POST {path} failed: {status} {data}")
        return data

    def test_messy_parser_edge_cases(self):
        raw = (
            "SKF 6205 brg - 4 nos - Rs 1,150\n"
            "24v pnp prox sensor Omron, qty 2, ₹1150\n"
            "Bolt M8 0 nos Rs 5\n"
            "Clamp free 3 pcs Rs 0\n"
            "Water pump seal 2 pcs 300/-\n"
        )
        parsed = matcher.parse_messy_inventory(raw)
        self.assertEqual(len(parsed), 5)

        # Comma-formatted price preserved, not leaked into name
        self.assertEqual(parsed[0]["part_code"], "6205")
        self.assertEqual(parsed[0]["quantity"], 4)
        self.assertEqual(parsed[0]["price_inr"], 1150)
        self.assertNotIn("150", parsed[0]["part_name"])
        self.assertNotIn("Rs", parsed[0]["part_name"])

        # Sensor
        self.assertEqual(parsed[1]["category"], "Sensor")
        self.assertEqual(parsed[1]["price_inr"], 1150)

        # 0 nos stays 0; Rs 5 does not leak
        self.assertEqual(parsed[2]["quantity"], 0)
        self.assertEqual(parsed[2]["price_inr"], 5)
        self.assertNotIn("Rs", parsed[2]["part_name"])

        # Rs 0 does not leak
        self.assertEqual(parsed[3]["quantity"], 3)
        self.assertEqual(parsed[3]["price_inr"], 0)
        self.assertNotIn("Rs", parsed[3]["part_name"])

        # Original wording preserved (NOT mutated to "Oil Seal")
        self.assertNotIn("oil", parsed[4]["part_name"].lower())
        self.assertIn("seal", parsed[4]["part_name"].lower())

        csv_raw = "part,qty,price\nFenner B-52 vb,5,\"1,340\"\n"
        parsed_csv = matcher.parse_messy_inventory(csv_raw)
        self.assertEqual(len(parsed_csv), 1)
        self.assertEqual(parsed_csv[0]["part_code"], "B-52")
        self.assertEqual(parsed_csv[0]["quantity"], 5)
        self.assertEqual(parsed_csv[0]["price_inr"], 1340)

        headerless = matcher.parse_messy_inventory("6205 bearing, 4, 420")
        self.assertEqual(headerless[0]["quantity"], 4)
        self.assertEqual(headerless[0]["price_inr"], 420)

        spaced_dims = matcher.parse_messy_inventory("Bearing 25 x 52 x 15 4 nos\nSKF 6205 brg 4 Rs420")
        self.assertEqual(spaced_dims[0]["quantity"], 4)
        self.assertNotIn("52", str(spaced_dims[0]["quantity"]))
        self.assertEqual(spaced_dims[1]["quantity"], 4)
        self.assertEqual(spaced_dims[1]["price_inr"], 420)
        self.assertNotIn("4", spaced_dims[1]["part_name"].split())

    def test_substitute_flag_and_distance_eta(self):
        # Generic searches must NOT mark every result as Same-Size Substitute
        for q in ("bearing", "belt", "24v"):
            res = self._get(f"/api/search?q={q}&zone=Hingna+MIDC")
            self.assertGreater(len(res["results"]), 0)
            for item in res["results"]:
                self.assertFalse(item["is_substitute"], f"False substitute for query '{q}' on {item['part_name']}")

        # "timing belt" should not falsely match V-Belts
        tb_res = self._get("/api/search?q=timing+belt&zone=Hingna+MIDC")
        self.assertEqual(len(tb_res["results"]), 0)

        # Dimension equivalence search SHOULD mark as substitute
        dim_res = self._get("/api/search?q=25x52x15&zone=Hingna+MIDC")
        self.assertGreater(len(dim_res["results"]), 0)
        self.assertTrue(any(r["is_substitute"] and "6205" in r["part_code"] for r in dim_res["results"]))

        # Butibori shop ETA should be significantly longer than Hingna shop ETA in delivery_etas
        belt_res = self._get("/api/search?q=B-52&zone=Hingna+MIDC")
        hingna = next(r for r in belt_res["results"] if r["supplier_zone"] == "Hingna MIDC")
        butibori = next(r for r in belt_res["results"] if r["supplier_zone"] == "Butibori MIDC")
        self.assertGreater(butibori["delivery_etas"]["Bike Boy Pickup"], 30)
        self.assertGreater(butibori["delivery_etas"]["Bike Boy Pickup"], hingna["delivery_etas"]["Bike Boy Pickup"])

    def test_security_pricing_state_machine_and_scoping(self):
        # 1. Invalid JSON body (list) -> 400
        status, data, _ = self._raw_request("/api/requests", "POST", raw_bytes=b"[1, 2, 3]")
        self.assertEqual(status, 400)

        # 2. Oversized request body -> 413 (or connection reset on Linux mid-upload)
        try:
            status, _, _ = self._raw_request("/api/parse-messy", "POST", raw_bytes=b"a" * (server.MAX_BODY_BYTES + 10))
            self.assertEqual(status, 413)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

        # 3. Unknown supplier_id -> 400
        status, _, _ = self._raw_request("/api/import-stock", "POST", payload={
            "supplier_id": 99999,
            "raw_text": "SKF 6205 2 nos Rs 400",
        })
        self.assertEqual(status, 400)

        # 4. Path traversal blocked
        status, _, _ = self._raw_request("/../db.py", "GET")
        self.assertEqual(status, 404)

        # 5. Client cannot forge XSS in broken_photo_data
        status, _, _ = self._raw_request("/api/requests", "POST", payload={
            "requester_factory": "Plant A",
            "requester_zone": "Hingna MIDC",
            "part_query": "SKF 6205",
            "part_id": 1,
            "delivery_option": "MIDC Runner",
            "quantity": 1,
            "broken_photo_data": 'x" onerror="alert(1)',
        })
        self.assertEqual(status, 400)

        # 6. Client cannot oversell stock
        status, _, _ = self._raw_request("/api/requests", "POST", payload={
            "requester_factory": "Plant A",
            "requester_zone": "Hingna MIDC",
            "part_query": "SKF 6205",
            "part_id": 1,
            "delivery_option": "MIDC Runner",
            "quantity": 50,
            "unit_price_inr": 1,
        })
        self.assertEqual(status, 409)
        shelf = self._get("/api/supplier-parts?supplier_id=1")
        part1 = next(p for p in shelf["parts"] if p["id"] == 1)
        self.assertEqual(part1["quantity"], 6)  # untouched

        # 7. Server ignores forged price, fee, and ETA
        order = self._post("/api/requests", {
            "client_id": "factory-alpha",
            "requester_factory": "Alpha Plant",
            "requester_zone": "Hingna MIDC",
            "part_query": "SKF 6205",
            "part_id": 1,
            "delivery_option": "MIDC Runner",
            "delivery_fee_inr": 0,
            "eta_minutes": 1,
            "unit_price_inr": 1,
            "quantity": 2,
            "broken_photo_data": VALID_PNG_DATA_URL,
        })
        req_id = order["request_id"]
        dash_alpha = self._get("/api/dashboard?client_id=factory-alpha")
        dash_beta = self._get("/api/dashboard?client_id=factory-beta")
        self.assertEqual(len(dash_alpha["my_requests"]), 1)
        self.assertEqual(len(dash_beta["my_requests"]), 0)
        created = dash_alpha["my_requests"][0]
        self.assertNotIn("client_id", created)
        self.assertNotIn("client_id", dash_alpha["requests"][0])
        self.assertEqual(created["unit_price_inr"], 410)
        self.assertEqual(created["delivery_fee_inr"], 40)
        self.assertGreaterEqual(created["eta_minutes"], 12)
        self.assertTrue(created["has_broken_photo"])
        self.assertFalse(created["has_counter_photo"])

        # 8. State machine rejects garbage & illegal transitions
        status, _, _ = self._raw_request("/api/requests/status", "POST", payload={"request_id": req_id, "status": "banana"})
        self.assertEqual(status, 400)
        status, _, _ = self._raw_request("/api/requests/status", "POST", payload={"request_id": req_id, "status": "Delivered"})
        self.assertEqual(status, 409)

        # 9. Photo-verify rejects empty & XSS payloads; accepts real PNG without overwriting broken photo
        status, _, _ = self._raw_request("/api/requests/photo-verify", "POST", payload={"request_id": req_id})
        self.assertEqual(status, 400)
        status, _, _ = self._raw_request("/api/requests/photo-verify", "POST", payload={
            "request_id": req_id,
            "counter_photo_data": 'x" onerror="alert(1)',
        })
        self.assertEqual(status, 400)
        self._post("/api/requests/photo-verify", {"request_id": req_id, "counter_photo_data": VALID_PNG_DATA_URL})
        st_b, raw_b, hdr_b = self._raw_request(f"/api/photo?request_id={req_id}&kind=broken")
        st_c, raw_c, hdr_c = self._raw_request(f"/api/photo?request_id={req_id}&kind=counter")
        self.assertEqual(st_b, 200)
        self.assertEqual(st_c, 200)
        self.assertEqual(hdr_c.get("Content-Type"), "image/png")
        self.assertEqual(raw_b, VALID_PNG_BYTES)
        self.assertEqual(raw_c, VALID_PNG_BYTES)

        # 10. Shop Decline restores stock exactly once
        self._post("/api/requests/status", {"request_id": req_id, "status": "Declined"})
        shelf_after = self._get("/api/supplier-parts?supplier_id=1")
        self.assertEqual(next(p for p in shelf_after["parts"] if p["id"] == 1)["quantity"], 6)
        status, _, _ = self._raw_request("/api/requests/status", "POST", payload={"request_id": req_id, "status": "Cancelled"})
        self.assertEqual(status, 409)  # cannot double-restore

    def test_duplicate_import_new_shop_sales_and_auto_expiry(self):
        # Register new shop: starts at 0/0 reliability and unverified
        new_shop = self._post("/api/suppliers", {
            "name": "Balaji Bearing House",
            "zone": "Hingna MIDC",
            "phone": "+91-98230-12345",
        })
        sid = new_shop["supplier_id"]
        dash = self._get("/api/dashboard")
        self.assertEqual(dash["metrics"]["suppliers_count"], 9)
        self.assertEqual(dash["metrics"]["verified_suppliers_count"], 8)
        sup_rec = next(s for s in dash["suppliers"] if s["id"] == sid)
        self.assertEqual(sup_rec["verified"], 0)
        self.assertEqual(sup_rec["trust_deliveries"], 0)
        self.assertEqual(sup_rec["total_orders"], 0)

        # Duplicate import updates existing row instead of duplicating
        imp1 = self._post("/api/import-stock", {
            "supplier_id": sid,
            "raw_text": "FAG 6204 brg 3 nos Rs 390",
            "fulfillment_mode": "Buy",
        })
        self.assertEqual(imp1["inserted"], 1)
        self.assertEqual(imp1["updated"], 0)

        imp2 = self._post("/api/import-stock", {
            "supplier_id": sid,
            "raw_text": "FAG 6204 brg 8 nos Rs 415",
            "fulfillment_mode": "Buy",
        })
        self.assertEqual(imp2["inserted"], 0)
        self.assertEqual(imp2["updated"], 1)
        shelf = self._get(f"/api/supplier-parts?supplier_id={sid}")
        self.assertEqual(len(shelf["parts"]), 1)
        self.assertEqual(shelf["parts"][0]["quantity"], 8)
        self.assertEqual(shelf["parts"][0]["price_inr"], 415)
        pid = shelf["parts"][0]["id"]

        # Valid full lifecycle multiplies sales by quantity (2 * 415 = 830) + seed (410) = 1240
        o = self._post("/api/requests", {
            "client_id": "sales-test",
            "requester_factory": "Sales Plant",
            "requester_zone": "Hingna MIDC",
            "part_query": "FAG 6204",
            "part_id": pid,
            "delivery_option": "Bike Boy Pickup",
            "quantity": 2,
        })
        oid = o["request_id"]
        self._post("/api/requests/status", {"request_id": oid, "status": "Packing Now"})
        self._post("/api/requests/status", {"request_id": oid, "status": "Runner Dispatched"})
        self._post("/api/requests/status", {"request_id": oid, "status": "Delivered"})
        dash2 = self._get("/api/dashboard")
        self.assertEqual(dash2["metrics"]["shop_earnings_inr"], 410 + 2 * 415)

        # Auto-expiry cancels stale Waiting Shop Confirmation and restores stock
        stale = self._post("/api/requests", {
            "client_id": "expire-test",
            "requester_factory": "Expire Plant",
            "requester_zone": "Hingna MIDC",
            "part_query": "FAG 6204",
            "part_id": pid,
            "delivery_option": "MIDC Runner",
            "quantity": 2,
        })
        stale_id = stale["request_id"]
        past_ist = db.format_ist(db.now_ist() - timedelta(minutes=70))
        conn = db.get_conn(self.db_path)
        try:
            conn.execute("UPDATE requests SET expires_at = ? WHERE id = ?", (past_ist, stale_id))
            conn.commit()
        finally:
            conn.close()
        dash3 = self._get("/api/dashboard?client_id=expire-test")
        self.assertEqual(dash3["my_requests"][0]["status"], "Cancelled")
        shelf_after = self._get(f"/api/supplier-parts?supplier_id={sid}")
        self.assertEqual(shelf_after["parts"][0]["quantity"], 6)  # 8 - 2 delivered; 2 expired restored

        # Price-on-call Buy part (price_inr=0) cannot be ordered directly -> 409
        self._post("/api/import-stock", {
            "supplier_id": sid,
            "raw_text": "Gasket kit 3 nos",
            "fulfillment_mode": "Buy",
        })
        shelf_g = self._get(f"/api/supplier-parts?supplier_id={sid}")
        gasket_id = next(p["id"] for p in shelf_g["parts"] if "Gasket" in p["part_name"])
        status_g, _, _ = self._raw_request("/api/requests", "POST", payload={
            "client_id": "gasket-test",
            "requester_factory": "Gasket Plant",
            "requester_zone": "Hingna MIDC",
            "part_query": "Gasket kit",
            "part_id": gasket_id,
            "delivery_option": "MIDC Runner",
            "quantity": 1,
        })
        self.assertEqual(status_g, 409)

        # Broadcast -> reply -> accept flow still works cleanly
        b_out = self._post("/api/requests", {
            "client_id": "bc-test",
            "requester_factory": "Test Plant",
            "requester_zone": "Hingna MIDC",
            "part_query": "24V Relay",
            "part_id": None,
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

        # Verify HEAD request on /api/health returns 200 (for uptime monitors)
        st_head, _, _ = self._raw_request("/api/health", "HEAD")
        self.assertEqual(st_head, 200)

        # Verify Vercel rewrite query-path routing & CORS preflight
        rewritten_health = self._get("/api/index.py?__path=/api/health")
        self.assertTrue(rewritten_health["ok"])
        opt_req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/search", method="OPTIONS")
        with self.opener.open(opt_req) as opt_res:
            self.assertEqual(opt_res.status, 204)
            self.assertEqual(opt_res.headers.get("Access-Control-Allow-Origin"), "*")

    def test_night_sos_cascade_pin_escalation_and_monday_report(self):
        # 1. Scan QR PACK-LINE-02 -> Tier 1 Locked Box + Tier 3 Idle Machine + Tier 4 Open Factory
        c1 = self._get("/api/night-sos/cascade?qr=PACK-LINE-02")
        self.assertEqual(c1["machine"]["qr_code"], "PACK-LINE-02")
        self.assertGreater(len(c1["tier1_locked_box"]), 0)
        self.assertGreater(len(c1["tier3_idle_machine"]), 0)
        self.assertGreater(len(c1["tier4_open_factory"]), 0)
        box_item = c1["tier1_locked_box"][0]

        # 2. Create Night SOS event & test wrong PIN -> 403, correct PIN -> 200 + decrements box
        ev = self._post("/api/night-sos/request", {
            "machine_qr": "PACK-LINE-02",
            "part_query": box_item["part_name"],
            "part_code": box_item["part_code"],
            "tier_used": "1_LOCKED_BOX",
            "source_label": box_item["box_name"],
            "box_item_id": box_item["id"],
            "quantity": 1,
            "unit_price_inr": box_item["unit_price_inr"],
        })
        ev_id = ev["event_id"]

        st_bad, _, _ = self._raw_request("/api/night-sos/unlock", "POST", payload={"event_id": ev_id, "pin": "0000"})
        self.assertEqual(st_bad, 403)

        unlock = self._post("/api/night-sos/unlock", {"event_id": ev_id, "pin": "2407"})
        self.assertEqual(unlock["status"], "UNLOCKED")

        # 3. Escalation -> Head Engineer approval for Tier 3 Idle Machine
        ev2 = self._post("/api/night-sos/request", {
            "machine_qr": "PACK-LINE-02",
            "part_query": c1["tier3_idle_machine"][0]["critical_part_name"],
            "part_code": c1["tier3_idle_machine"][0]["critical_part_code"],
            "tier_used": "3_IDLE_MACHINE",
            "source_label": c1["tier3_idle_machine"][0]["machine_name"],
            "quantity": 1,
        })
        esc_res = self._post("/api/night-sos/escalate", {"event_id": ev2["event_id"]})
        self.assertEqual(esc_res["status"], "ESCALATED_HEAD_ENG")
        app_res = self._post("/api/night-sos/engineer-approve", {"event_id": ev2["event_id"]})
        self.assertEqual(app_res["status"], "ENGINEER_APPROVED")

        # 4. Monday Morning Report shows reorder items, and replenish restocks box
        rep = self._get("/api/night-sos/report")
        self.assertGreater(len(rep["reorder_list"]), 0)
        self.assertEqual(len(rep["events"]), 2)
        self._post("/api/night-sos/replenish", {})
        rep2 = self._get("/api/night-sos/report")
        for b in rep2["box_items"]:
            self.assertGreaterEqual(b["quantity"], b["min_threshold"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
