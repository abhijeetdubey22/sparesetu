"""Threaded HTTP + JSON REST API server for SpareSetu."""
import base64
import binascii
import json
import mimetypes
import os
import re
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Tuple
from urllib.parse import parse_qs, urlparse

import db
import matcher

STATIC_DIR = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "public"))
MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_PHOTO_BYTES = 512 * 1024  # 512 KB decoded
_DATA_URL_RE = re.compile(r"^data:image/(jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=\s]+)$", re.I)
_DB_READY = False


class PayloadTooLargeError(Exception):
    """Raised when HTTP request body exceeds MAX_BODY_BYTES (HTTP 413)."""


def _ensure_db():
    global _DB_READY
    if not _DB_READY:
        db.init_db()
        _DB_READY = True


def _decode_and_validate_photo(photo_data: str) -> Tuple[str, bytes]:
    """Validate a base64 image data URL and return (mime_type, raw_bytes)."""
    if not isinstance(photo_data, str):
        raise ValueError("Photo must be a base64 image data URL")
    s = photo_data.strip()
    m = _DATA_URL_RE.match(s)
    if not m:
        raise ValueError("Only JPEG, PNG, or WebP base64 images are allowed")
    subtype = m.group(1).lower()
    mime = "image/jpeg" if subtype == "jpg" else f"image/{subtype}"
    b64 = re.sub(r"\s+", "", m.group(2))
    try:
        raw = base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Invalid base64 image payload")
    if len(raw) == 0 or len(raw) > MAX_PHOTO_BYTES:
        raise ValueError("Photo must be non-empty and under 512 KB")

    # Verify image magic bytes match declared MIME type
    valid_sig = (
        (mime == "image/jpeg" and raw.startswith(b"\xff\xd8\xff"))
        or (mime == "image/png" and raw.startswith(b"\x89PNG\r\n\x1a\n"))
        or (mime == "image/webp" and len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP")
    )
    if not valid_sig:
        raise ValueError("Image file content does not match declared format")
    return mime, raw


def _validate_photo_data(photo_data, required: bool = False) -> str:
    if photo_data is None or photo_data == "":
        if required:
            raise ValueError("A valid counter photo (JPEG/PNG/WebP) is required")
        return ""
    mime, raw = _decode_and_validate_photo(photo_data)
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


class handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, payload, status: int = 200, close: bool = False):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if close:
            self.send_header("Connection", "close")
            self.close_connection = True
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        try:
            _ensure_db()
            path, _ = self._resolve_path_and_qs()
            if path == "/api/health":
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("X-Content-Type-Options", "nosniff")
                self._send_cors_headers()
                self.end_headers()
                return
            rel = "index.html" if path in ("/", "/server.py", "/api/index.py") else path.lstrip("/")
            target = os.path.realpath(os.path.join(STATIC_DIR, rel))
            if os.path.commonpath([STATIC_DIR, target]) != STATIC_DIR or not os.path.isfile(target):
                self.send_response(404)
                self.end_headers()
                return
            ctype, _ = mimetypes.guess_type(target)
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(os.path.getsize(target)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
        except Exception:
            self.send_response(500)
            self.end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json(self) -> dict:
        raw_len = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_len)
        except (TypeError, ValueError):
            raise ValueError("Invalid Content-Length header")
        if length < 0:
            raise ValueError("Invalid Content-Length header")
        if length > MAX_BODY_BYTES:
            raise PayloadTooLargeError("Request body exceeds 2 MB limit")
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object")
        return parsed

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
                self._send_json({"ok": True, "app": "SpareSetu", "ist_hour": db.now_ist().hour})
                return

            if path == "/api/search":
                q = qs.get("q", [""])[0]
                zone = qs.get("zone", ["Hingna MIDC"])[0]
                mode = qs.get("mode", ["ALL"])[0]
                night = qs.get("night", ["0"])[0] == "1"
                results = db.search_parts(q, requester_zone=zone, mode_filter=mode, night_shift=night)
                self._send_json({
                    "results": results,
                    "zones": list(matcher.ZONE_COORDS.keys()),
                    "delivery_options": matcher.DELIVERY_OPTIONS,
                    "ist_hour": db.now_ist().hour,
                })
                return

            if path == "/api/monday-report":
                self._send_json(db.get_monday_report())
                return

            if path == "/api/dashboard":
                client_id = (qs.get("client_id", [""])[0] or "").strip()[:64]
                self._send_json(db.get_dashboard_state(client_id=client_id))
                return

            if path == "/api/supplier-parts":
                sid = int(qs.get("supplier_id", ["1"])[0])
                self._send_json({"parts": db.get_supplier_parts(sid)})
                return

            if path == "/api/night-sos/cascade":
                qr = qs.get("qr", [""])[0]
                q = qs.get("q", [""])[0]
                zone = qs.get("zone", ["Hingna MIDC"])[0]
                self._send_json(db.night_sos_cascade(machine_qr=qr, part_query=q, zone=zone))
                return

            if path == "/api/night-sos/report":
                self._send_json(db.get_night_sos_report())
                return

            if path == "/api/photo":
                req_id = int(qs.get("request_id", [""])[0])
                kind = qs.get("kind", ["counter"])[0]
                data_url, _ = db.get_request_photo(req_id, kind)
                if not data_url:
                    self._send_json({"error": "Photo not found"}, status=404)
                    return
                mime, raw = _decode_and_validate_photo(data_url)
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "private, max-age=300")
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(raw)
                return

            if path.startswith("/api/"):
                self._send_json({"error": f"Unknown API endpoint: {path}"}, status=404)
                return

            rel = "index.html" if path == "/" else path.lstrip("/")
            target = os.path.realpath(os.path.join(STATIC_DIR, rel))
            if os.path.commonpath([STATIC_DIR, target]) != STATIC_DIR or not os.path.isfile(target):
                self._send_json({"error": "Not Found"}, status=404)
                return

            ctype, _ = mimetypes.guess_type(target)
            with open(target, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)
        except LookupError as exc:
            self._send_json({"error": str(exc)}, status=404)
        except (ValueError, TypeError) as exc:
            self._send_json({"error": f"Bad request: {exc}"}, status=400)
        except Exception as exc:
            print(f"[SpareSetu GET Error] {exc}", file=sys.stderr)
            self._send_json({"error": "Internal server error"}, status=500)

    def do_POST(self):
        try:
            _ensure_db()
            path, _ = self._resolve_path_and_qs()
            try:
                body = self._read_json()
            except PayloadTooLargeError as exc:
                self._send_json({"error": str(exc)}, status=413, close=True)
                return
            except (ValueError, UnicodeDecodeError) as exc:
                self._send_json({"error": f"Invalid JSON body: {exc}"}, status=400)
                return

            if path == "/api/parse-messy":
                raw_text = str(body.get("raw_text", ""))
                parsed_items = matcher.parse_messy_inventory(raw_text)
                self._send_json({"parsed": parsed_items})
                return

            if path == "/api/import-stock":
                supplier_id = int(body.get("supplier_id"))
                raw_text = str(body.get("raw_text", ""))
                fulfillment_mode = str(body.get("fulfillment_mode", "Buy"))
                source_format = str(body.get("source_format", "Notebook/WhatsApp"))
                parsed_items = matcher.parse_messy_inventory(raw_text)
                if not parsed_items:
                    self._send_json({"error": "No parts could be detected"}, status=400)
                    return
                stats = db.add_supplier_parts(supplier_id, parsed_items, fulfillment_mode, source_format)
                self._send_json({"ok": True, **stats, "parsed": parsed_items})
                return

            if path == "/api/requests":
                part_id = body.get("part_id")
                if part_id is not None and part_id != "":
                    part_id = int(part_id)
                else:
                    part_id = None
                raw_photo = body.get("broken_photo_data")
                if raw_photo is None:
                    raw_photo = body.get("photo_data", "")
                safe_broken_photo = _validate_photo_data(raw_photo, required=False)

                req_id = db.create_request(
                    requester_factory=str(body.get("requester_factory", "Hingna Packaging Pvt Ltd")),
                    requester_zone=str(body.get("requester_zone", "Hingna MIDC")),
                    part_query=str(body.get("part_query", "")),
                    part_id=part_id,
                    supplier_id=None,  # Derived strictly from DB part record
                    mode=str(body.get("mode", "Buy")),
                    downtime_cost_hr=int(body.get("downtime_cost_hr", 12000)),
                    delivery_option=str(body.get("delivery_option", "MIDC Runner")),
                    quantity=int(body.get("quantity", 1)),
                    broken_photo_data=safe_broken_photo,
                    client_id=str(body.get("client_id", "")).strip()[:64],
                )
                self._send_json({"ok": True, "request_id": req_id})
                return

            if path == "/api/requests/escalate":
                req_id = int(body.get("request_id"))
                db.escalate_to_supervisor(req_id)
                self._send_json({"ok": True})
                return

            if path == "/api/requests/status":
                req_id = int(body.get("request_id"))
                next_status = str(body.get("status", "")).strip()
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
                name = str(body.get("name") or "").strip()
                if not name:
                    self._send_json({"error": "Shop name required"}, status=400)
                    return
                sid = db.register_supplier(
                    name=name,
                    zone=str(body.get("zone", "Hingna MIDC")),
                    phone=str(body.get("phone", "+91-98230-00000")),
                    supplier_type=str(body.get("supplier_type", "Dealer")),
                    address=str(body.get("address", "")),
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
                raw_photo = body.get("counter_photo_data")
                if raw_photo is None:
                    raw_photo = body.get("photo_data", "")
                safe_counter_photo = _validate_photo_data(raw_photo, required=True)
                db.verify_request_photo(req_id, counter_photo_data=safe_counter_photo)
                self._send_json({"ok": True})
                return

            if path == "/api/broadcast/reply":
                reply_id = db.add_broadcast_reply(
                    req_id=int(body.get("request_id")),
                    supplier_name=str(body.get("supplier_name", "Mahalaxmi Industrial Spares")),
                    zone=str(body.get("zone", "Hingna MIDC")),
                    phone=str(body.get("phone", "+91-98230-22109")),
                    offer_mode=str(body.get("offer_mode", "Buy")),
                    price_inr=int(body.get("price_inr", 430)),
                    eta_minutes=int(body.get("eta_minutes", 14)),
                    note=str(body.get("note", "Ready at counter for immediate pickup")),
                )
                self._send_json({"ok": True, "reply_id": reply_id})
                return

            if path == "/api/night-sos/request":
                box_id = body.get("box_item_id")
                res = db.create_night_sos_event(
                    machine_qr=str(body.get("machine_qr", "")),
                    part_query=str(body.get("part_query", "")),
                    tier_used=str(body.get("tier_used", "1_LOCKED_BOX")),
                    source_label=str(body.get("source_label", "Main Gate Night SOS Box #1")),
                    part_code=str(body.get("part_code", "")),
                    box_item_id=int(box_id) if box_id is not None and box_id != "" else None,
                    quantity=int(body.get("quantity", 1)),
                    unit_price_inr=int(body.get("unit_price_inr", 0)),
                )
                self._send_json({"ok": True, **res})
                return

            if path == "/api/night-sos/unlock":
                ev_id = int(body.get("event_id"))
                pin = str(body.get("pin", ""))
                self._send_json(db.unlock_night_sos_box(ev_id, pin))
                return

            if path == "/api/night-sos/escalate":
                ev_id = int(body.get("event_id"))
                self._send_json(db.escalate_night_sos_event(ev_id))
                return

            if path == "/api/night-sos/engineer-approve":
                ev_id = int(body.get("event_id"))
                self._send_json(db.engineer_approve_night_sos(ev_id))
                return

            if path == "/api/night-sos/replenish":
                self._send_json(db.replenish_night_sos_box())
                return

            self._send_json({"error": f"Unknown API endpoint: {path}"}, status=404)
        except PermissionError as exc:
            self._send_json({"error": str(exc)}, status=403)
        except db.ConflictError as exc:
            self._send_json({"error": str(exc)}, status=409)
        except LookupError as exc:
            self._send_json({"error": str(exc)}, status=404)
        except (ValueError, TypeError, KeyError, sqlite3.IntegrityError) as exc:
            self._send_json({"error": f"Bad request: {exc}"}, status=400)
        except Exception as exc:
            print(f"[SpareSetu POST Error] {exc}", file=sys.stderr)
            self._send_json({"error": "Internal server error"}, status=500)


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
