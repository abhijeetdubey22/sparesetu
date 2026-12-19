"""Threaded HTTP + JSON REST API server for SpareSetu."""
import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import db
import matcher

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")
_DB_READY = False


def _ensure_db():
    global _DB_READY
    if not _DB_READY:
        db.init_db()
        _DB_READY = True


class handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, payload, status: int = 200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def _resolve_path_and_qs(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        path = qs.pop("__path", [parsed.path])[0]
        return path, qs

    def do_GET(self):
        try:
            _ensure_db()
            path, qs = self._resolve_path_and_qs()
            if path in ("/server.py", "/api/index.py"):
                path = "/"

            if path == "/api/health":
                self._send_json({"ok": True, "app": "SpareSetu"})
                return

            if path == "/api/search":
                q = qs.get("q", [""])[0]
                zone = qs.get("zone", ["Hingna MIDC"])[0]
                mode = qs.get("mode", ["ALL"])[0]
                night = qs.get("night", ["0"])[0] == "1"
                results = db.search_parts(q, requester_zone=zone, mode_filter=mode, night_shift=night)
                self._send_json({"results": results, "zones": list(matcher.ZONE_COORDS.keys())})
                return

            if path == "/api/dashboard":
                self._send_json(db.get_dashboard_state())
                return

            if path == "/api/supplier-parts":
                sid = int(qs.get("supplier_id", ["1"])[0])
                self._send_json({"parts": db.get_supplier_parts(sid)})
                return

            if path.startswith("/api/"):
                self._send_json({"error": f"Unknown API endpoint: {path}"}, status=404)
                return

            rel = "index.html" if path == "/" else path.lstrip("/")
            target = os.path.normpath(os.path.join(STATIC_DIR, rel))
            if not target.startswith(STATIC_DIR) or not os.path.isfile(target):
                self._send_json({"error": "Not Found"}, status=404)
                return

            ctype, _ = mimetypes.guess_type(target)
            with open(target, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (ValueError, TypeError) as exc:
            self._send_json({"error": f"Bad request: {exc}"}, status=400)
        except Exception as exc:
            self._send_json({"error": f"Server error: {exc}"}, status=500)

    def do_POST(self):
        try:
            _ensure_db()
            path, _ = self._resolve_path_and_qs()
            try:
                body = self._read_json()
            except Exception:
                self._send_json({"error": "Invalid JSON body"}, status=400)
                return

            if path == "/api/parse-messy":
                raw_text = body.get("raw_text", "")
                parsed_items = matcher.parse_messy_inventory(raw_text)
                self._send_json({"parsed": parsed_items})
                return

            if path == "/api/import-stock":
                supplier_id = int(body.get("supplier_id", 1))
                raw_text = body.get("raw_text", "")
                fulfillment_mode = body.get("fulfillment_mode", "Buy")
                source_format = body.get("source_format", "Notebook/WhatsApp")
                parsed_items = matcher.parse_messy_inventory(raw_text)
                if not parsed_items:
                    self._send_json({"error": "No parts could be detected"}, status=400)
                    return
                count = db.add_supplier_parts(supplier_id, parsed_items, fulfillment_mode, source_format)
                self._send_json({"ok": True, "inserted": count, "parsed": parsed_items})
                return

            if path == "/api/requests":
                req_id = db.create_request(
                    requester_factory=body.get("requester_factory", "Hingna Packaging Pvt Ltd"),
                    requester_zone=body.get("requester_zone", "Hingna MIDC"),
                    part_query=body.get("part_query", ""),
                    part_id=body.get("part_id"),
                    supplier_id=body.get("supplier_id"),
                    mode=body.get("mode", "Buy"),
                    downtime_cost_hr=int(body.get("downtime_cost_hr", 12000)),
                    eta_minutes=int(body.get("eta_minutes", 18)),
                    delivery_option=body.get("delivery_option", "MIDC Runner"),
                    delivery_fee_inr=int(body.get("delivery_fee_inr", 40)),
                    unit_price_inr=int(body.get("unit_price_inr", 0)),
                    quantity=int(body.get("quantity", 1)),
                    photo_data=body.get("photo_data", ""),
                )
                self._send_json({"ok": True, "request_id": req_id})
                return

            if path == "/api/requests/status":
                req_id = int(body.get("request_id"))
                next_status = body.get("status", "Runner Dispatched")
                db.advance_request_status(req_id, next_status)
                self._send_json({"ok": True})
                return

            if path == "/api/broadcast/accept":
                req_id = int(body.get("request_id"))
                reply_id = int(body.get("reply_id"))
                db.accept_broadcast_offer(req_id, reply_id)
                self._send_json({"ok": True})
                return

            if path == "/api/suppliers":
                name = (body.get("name") or "").strip()
                if not name:
                    self._send_json({"error": "Shop name required"}, status=400)
                    return
                sid = db.register_supplier(
                    name=name,
                    zone=body.get("zone", "Hingna MIDC"),
                    phone=body.get("phone", "+91-98230-00000"),
                    supplier_type=body.get("supplier_type", "Dealer"),
                    address=body.get("address", ""),
                )
                self._send_json({"ok": True, "supplier_id": sid})
                return

            if path == "/api/parts/update":
                part_id = int(body.get("part_id"))
                qty = body.get("quantity")
                price = body.get("price_inr")
                db.update_part_stock(
                    part_id,
                    quantity=int(qty) if qty is not None else None,
                    price_inr=int(price) if price is not None else None,
                )
                self._send_json({"ok": True})
                return

            if path == "/api/requests/photo-verify":
                req_id = int(body.get("request_id"))
                db.verify_request_photo(req_id, photo_data=body.get("photo_data", ""))
                self._send_json({"ok": True})
                return

            if path == "/api/broadcast/reply":
                reply_id = db.add_broadcast_reply(
                    req_id=int(body.get("request_id")),
                    supplier_name=body.get("supplier_name", "Mahalaxmi Industrial Spares"),
                    zone=body.get("zone", "Hingna MIDC"),
                    phone=body.get("phone", "+91-98230-22109"),
                    offer_mode=body.get("offer_mode", "Buy"),
                    price_inr=int(body.get("price_inr", 430)),
                    eta_minutes=int(body.get("eta_minutes", 14)),
                    note=body.get("note", "Ready at counter for immediate pickup"),
                )
                self._send_json({"ok": True, "reply_id": reply_id})
                return

            self._send_json({"error": f"Unknown API endpoint: {path}"}, status=404)
        except (ValueError, TypeError) as exc:
            self._send_json({"error": f"Bad request: {exc}"}, status=400)
        except Exception as exc:
            self._send_json({"error": f"Server error: {exc}"}, status=500)


def run_server(host: str = "", port: int = 0):
    env_port = os.environ.get("PORT")
    resolved_port = port or int(env_port or 8000)
    resolved_host = host or ("0.0.0.0" if env_port else "127.0.0.1")
    db.init_db()
    server = ThreadingHTTPServer((resolved_host, resolved_port), handler)
    print(f"SpareSetu running at http://{resolved_host}:{resolved_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


# Alias for local tests/imports
SpareSetuHandler = handler

if __name__ == "__main__":
    run_server()
