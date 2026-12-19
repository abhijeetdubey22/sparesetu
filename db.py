"""SQLite persistence and Nagpur MIDC/MIHAN seed data for SpareSetu."""
import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional

from matcher import ZONE_COORDS, estimate_eta_minutes, haversine_km, score_part_match

def _default_db_path() -> str:
    # NOTE: On Vercel serverless, /tmp is writable but ephemeral across cold starts.
    # For production persistence, swap sqlite3 for Turso (libSQL), Neon Postgres, or Supabase.
    if os.environ.get("VERCEL"):
        return "/tmp/sparesetu.db"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "sparesetu.db")


DB_PATH = _default_db_path()


def _format_freshness(updated_at: str) -> str:
    try:
        dt = datetime.strptime(str(updated_at)[:16], "%Y-%m-%d %H:%M")
        mins = max(0, int((datetime.now() - dt).total_seconds() // 60))
        if mins < 2:
            return "Confirmed just now"
        if mins < 60:
            return f"Confirmed {mins}m ago"
        hrs = mins // 60
        if hrs < 24:
            return f"Confirmed {hrs}h ago"
        days = hrs // 24
        return f"Listed {days}d ago — confirm first"
    except Exception:
        return "Confirm stock first"


def get_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[str] = None, seed: bool = True) -> None:
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            supplier_type TEXT NOT NULL, -- 'Dealer' | 'Repair Shop' | 'Peer Factory'
            zone TEXT NOT NULL,
            address TEXT NOT NULL,
            phone TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            lends_parts INTEGER NOT NULL DEFAULT 0,
            verified INTEGER NOT NULL DEFAULT 1,
            night_open INTEGER NOT NULL DEFAULT 0,
            trust_deliveries INTEGER NOT NULL DEFAULT 12,
            total_orders INTEGER NOT NULL DEFAULT 12
        );

        CREATE TABLE IF NOT EXISTS parts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER NOT NULL,
            part_name TEXT NOT NULL,
            part_code TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'General Spare',
            aliases TEXT NOT NULL DEFAULT '',
            quantity INTEGER NOT NULL DEFAULT 1,
            price_inr INTEGER NOT NULL DEFAULT 0,
            fulfillment_mode TEXT NOT NULL DEFAULT 'Buy', -- 'Buy' | 'Borrow & Replace' | 'Both'
            source_format TEXT NOT NULL DEFAULT 'Seed',
            updated_at TEXT NOT NULL,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        );

        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requester_factory TEXT NOT NULL,
            requester_zone TEXT NOT NULL,
            part_query TEXT NOT NULL,
            part_id INTEGER,
            supplier_id INTEGER,
            mode TEXT NOT NULL, -- 'Buy' | 'Borrow & Replace' | 'Urgent Broadcast'
            delivery_option TEXT NOT NULL DEFAULT 'MIDC Runner',
            delivery_fee_inr INTEGER NOT NULL DEFAULT 40,
            unit_price_inr INTEGER NOT NULL DEFAULT 0,
            quantity INTEGER NOT NULL DEFAULT 1,
            photo_verified INTEGER NOT NULL DEFAULT 0,
            photo_data TEXT NOT NULL DEFAULT '',
            return_due TEXT NOT NULL DEFAULT '',
            gate_pass_code TEXT NOT NULL DEFAULT '',
            urgency TEXT NOT NULL DEFAULT 'LINE_DOWN',
            downtime_cost_hr INTEGER NOT NULL DEFAULT 12000,
            eta_minutes INTEGER NOT NULL DEFAULT 20,
            status TEXT NOT NULL DEFAULT 'Requested',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS broadcast_replies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id INTEGER NOT NULL,
            supplier_name TEXT NOT NULL,
            zone TEXT NOT NULL,
            phone TEXT NOT NULL,
            offer_mode TEXT NOT NULL,
            price_inr INTEGER NOT NULL DEFAULT 0,
            eta_minutes INTEGER NOT NULL DEFAULT 18,
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (request_id) REFERENCES requests(id)
        );
        """
    )
    # Safe migrations for existing DB files
    _ensure_column(conn, "suppliers", "night_open", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(conn, "suppliers", "trust_deliveries", "INTEGER NOT NULL DEFAULT 12")
    _ensure_column(conn, "suppliers", "total_orders", "INTEGER NOT NULL DEFAULT 12")
    _ensure_column(conn, "requests", "delivery_option", "TEXT NOT NULL DEFAULT 'MIDC Runner'")
    _ensure_column(conn, "requests", "delivery_fee_inr", "INTEGER NOT NULL DEFAULT 40")
    _ensure_column(conn, "requests", "unit_price_inr", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(conn, "requests", "quantity", "INTEGER NOT NULL DEFAULT 1")
    _ensure_column(conn, "requests", "photo_verified", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(conn, "requests", "photo_data", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "requests", "return_due", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "requests", "gate_pass_code", "TEXT NOT NULL DEFAULT ''")
    conn.commit()

    if seed:
        count = cur.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
        if count == 0:
            _seed_nagpur_ecosystem(conn)
        elif cur.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 0:
            conn.execute(
                """
                INSERT INTO requests (
                    requester_factory, requester_zone, part_query, part_id, supplier_id,
                    mode, delivery_option, delivery_fee_inr, unit_price_inr,
                    photo_verified, gate_pass_code, urgency, downtime_cost_hr, eta_minutes, status, created_at
                )
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    "Hingna Packaging Pvt Ltd (Hingna MIDC)", "Hingna MIDC",
                    "SKF 6205-2Z Deep Groove Ball Bearing", 1, 1,
                    "Buy", "MIDC Runner", 40, 410,
                    1, "SS-NAG-1001", "LINE_DOWN", 12000, 16, "Delivered",
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                ),
            )
            conn.commit()
    conn.close()


def _ensure_column(conn: sqlite3.Connection, table: str, col: str, col_def: str) -> None:
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if col not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")


def _seed_nagpur_ecosystem(conn: sqlite3.Connection) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    suppliers = [
        ("Vidarbha Bearing & Mill Stores", "Dealer", "Hingna MIDC", "Plot J-14, Hingna MIDC", "+91-98230-11401", 21.1135, 78.9968, 0, 1, 0, 28),
        ("Mahalaxmi Industrial Spares", "Dealer", "Hingna MIDC", "Near T-Point, Hingna Road", "+91-98230-22109", 21.1180, 79.0021, 0, 1, 0, 19),
        ("Orange City Pneumatics & Valves", "Dealer", "Hingna MIDC", "E-28, Hingna MIDC", "+91-98230-44510", 21.1062, 78.9895, 0, 1, 0, 15),
        ("Sahyadri Auto-Tech & Packaging", "Peer Factory", "Hingna MIDC", "F-42, Hingna MIDC", "+91-98230-77820", 21.1095, 78.9922, 1, 1, 1, 14),
        ("Nagpur Precision Works", "Repair Shop", "Wadi", "Amravati Road, Wadi", "+91-98230-55912", 21.1485, 78.9975, 0, 1, 0, 11),
        ("Vidarbha Agro-Pack Unit 2", "Peer Factory", "MIHAN SEZ", "Sector 4, MIHAN", "+91-98230-88134", 21.0575, 79.0462, 1, 1, 1, 9),
        ("Deccan Automation & Sensors", "Dealer", "MIHAN SEZ", "Central Facility, MIHAN", "+91-98230-99041", 21.0532, 79.0510, 0, 1, 0, 22),
        ("Butibori Mill & Belt House", "Dealer", "Butibori MIDC", "A-19, Butibori MIDC", "+91-98230-66320", 20.9240, 78.9970, 0, 1, 0, 17),
    ]
    conn.executemany(
        "INSERT INTO suppliers (name, supplier_type, zone, address, phone, lat, lon, lends_parts, verified, night_open, trust_deliveries, total_orders) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        [s + (s[10],) for s in suppliers],
    )
    conn.commit()

    parts = [
        (1, "SKF 6205-2Z Deep Groove Ball Bearing", "6205-2Z", "Bearing", "6205 bearing, 25x52x15, 6205zz, skf 6205", 6, 410, "Buy", "Seed", now),
        (1, "Fenner B-52 Industrial V-Belt", "B-52", "Belt", "b52 belt, 17x1320, v-belt b52", 4, 340, "Buy", "Seed", now),
        (2, "SKF 6305-2RS Ball Bearing", "6305-2RS", "Bearing", "6305 bearing, 25x62x17", 3, 540, "Buy", "Seed", now),
        (2, "Schneider 24V Coil Contactor 18A", "LC1D18", "Electrical", "contactor 18a, 24v contactor", 2, 1450, "Buy", "Seed", now),
        (3, "Festo 24V DC Solenoid Valve 5/2", "MFH-5-1/4", "Valve", "24v solenoid valve, pneumatic valve 5/2", 2, 2150, "Buy", "Seed", now),
        (4, "SKF 6205-2Z Ball Bearing (Emergency Store)", "6205-2Z", "Bearing", "6205 bearing, 25x52x15, spare bearing", 2, 0, "Borrow & Replace", "Seed", now),
        (4, "Omron M12 24V PNP Proximity Sensor", "E2B-M12", "Sensor", "24v pnp sensor, prox sensor m12, proximity", 1, 0, "Borrow & Replace", "Seed", now),
        (5, "NBC 6206-2Z Ball Bearing", "6206-2Z", "Bearing", "6206 bearing, 30x62x16", 5, 460, "Buy", "Seed", now),
        (6, "Festo 24V DC Solenoid Valve (Idle Spare)", "MFH-5-1/4", "Valve", "24v solenoid valve, pneumatic valve", 1, 0, "Borrow & Replace", "Seed", now),
        (7, "Omron M12 24V PNP Proximity Sensor", "E2B-M12", "Sensor", "24v pnp proximity sensor, m12 pnp", 5, 1180, "Buy", "Seed", now),
        (8, "Gates B-52 Heavy Duty V-Belt", "B-52", "Belt", "b52 v-belt, 17x1320", 8, 360, "Buy", "Seed", now),
    ]
    conn.executemany(
        "INSERT INTO parts (supplier_id, part_name, part_code, category, aliases, quantity, price_inr, fulfillment_mode, source_format, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        parts,
    )
    # Seed 1 completed Hingna MIDC pilot order so Judge Impact & Khata are immediately meaningful
    conn.execute(
        """
        INSERT INTO requests (
            requester_factory, requester_zone, part_query, part_id, supplier_id,
            mode, delivery_option, delivery_fee_inr, unit_price_inr,
            photo_verified, gate_pass_code, urgency, downtime_cost_hr, eta_minutes, status, created_at
        )
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            "Hingna Packaging Pvt Ltd (Hingna MIDC)", "Hingna MIDC",
            "SKF 6205-2Z Deep Groove Ball Bearing", 1, 1,
            "Buy", "MIDC Runner", 40, 410,
            1, "SS-NAG-1001", "LINE_DOWN", 12000, 16, "Delivered", now,
        ),
    )
    conn.commit()


def search_parts(
    query: str,
    requester_zone: str = "Hingna MIDC",
    mode_filter: str = "ALL",
    night_shift: bool = False,
    db_path: Optional[str] = None,
) -> List[Dict]:
    conn = get_conn(db_path)
    rows = conn.execute(
        """
        SELECT p.*, s.name AS supplier_name, s.supplier_type, s.zone AS supplier_zone,
               s.address, s.phone, s.lat, s.lon, s.night_open, s.trust_deliveries, s.total_orders
        FROM parts p
        JOIN suppliers s ON p.supplier_id = s.id
        WHERE p.quantity > 0
        """
    ).fetchall()
    conn.close()

    r_lat, r_lon = ZONE_COORDS.get(requester_zone, ZONE_COORDS["Hingna MIDC"])
    matches: List[Dict] = []
    for row in rows:
        item = dict(row)
        if mode_filter != "ALL" and item["fulfillment_mode"] != mode_filter:
            continue
        conf = score_part_match(query, item) if query.strip() else 100
        if query.strip() and conf < 42:
            continue
        dist = haversine_km(r_lat, r_lon, item["lat"], item["lon"])
        eta = estimate_eta_minutes(dist)
        item["match_confidence"] = conf
        item["distance_km"] = dist
        item["eta_minutes"] = eta
        item["is_open_now"] = bool(item["night_open"]) if night_shift else True
        item["is_substitute"] = bool(query.strip() and conf < 95 and conf >= 75)
        item["freshness_label"] = _format_freshness(item.get("updated_at", ""))
        matches.append(item)

    matches.sort(key=lambda x: (not x["is_open_now"], -x["match_confidence"], x["eta_minutes"], x["distance_km"]))
    return matches


def add_supplier_parts(
    supplier_id: int,
    parsed_parts: List[Dict],
    fulfillment_mode: str = "Buy",
    source_format: str = "Notebook/WhatsApp",
    db_path: Optional[str] = None,
) -> int:
    conn = get_conn(db_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    inserted = 0
    for p in parsed_parts:
        conn.execute(
            """
            INSERT INTO parts (supplier_id, part_name, part_code, category, aliases, quantity, price_inr, fulfillment_mode, source_format, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (
                supplier_id,
                p["part_name"],
                p["part_code"],
                p["category"],
                p["aliases"],
                p["quantity"],
                p["price_inr"],
                fulfillment_mode,
                source_format,
                now,
            ),
        )
        inserted += 1
    conn.commit()
    conn.close()
    return inserted


def create_request(
    requester_factory: str,
    requester_zone: str,
    part_query: str,
    part_id: Optional[int],
    supplier_id: Optional[int],
    mode: str,
    downtime_cost_hr: int = 12000,
    eta_minutes: int = 18,
    delivery_option: str = "MIDC Runner",
    delivery_fee_inr: int = 40,
    unit_price_inr: int = 0,
    quantity: int = 1,
    photo_data: str = "",
    db_path: Optional[str] = None,
) -> int:
    from datetime import timedelta
    conn = get_conn(db_path)
    now_dt = datetime.now()
    now = now_dt.strftime("%Y-%m-%d %H:%M")
    qty = max(1, quantity)
    return_due = (now_dt + timedelta(hours=48)).strftime("%d %b %Y, %I:%M %p") if mode == "Borrow & Replace" else ""
    status = "Waiting Shop Confirmation" if part_id else "Broadcast Sent"
    if part_id and unit_price_inr == 0:
        row = conn.execute("SELECT price_inr FROM parts WHERE id = ?", (part_id,)).fetchone()
        if row:
            unit_price_inr = row["price_inr"]
    cur = conn.execute(
        """
        INSERT INTO requests (
            requester_factory, requester_zone, part_query, part_id, supplier_id,
            mode, delivery_option, delivery_fee_inr, unit_price_inr, quantity,
            photo_data, return_due,
            urgency, downtime_cost_hr, eta_minutes, status, created_at
        )
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            requester_factory, requester_zone, part_query, part_id, supplier_id,
            mode, delivery_option, delivery_fee_inr, unit_price_inr, qty,
            photo_data, return_due,
            "LINE_DOWN", downtime_cost_hr, eta_minutes, status, now,
        ),
    )
    req_id = cur.lastrowid
    gate_pass = f"SS-NAG-{1000 + req_id}"
    conn.execute("UPDATE requests SET gate_pass_code = ? WHERE id = ?", (gate_pass, req_id))
    if part_id:
        conn.execute("UPDATE parts SET quantity = MAX(0, quantity - ?) WHERE id = ?", (qty, part_id))
    conn.commit()
    conn.close()
    return req_id


def advance_request_status(req_id: int, next_status: str, db_path: Optional[str] = None) -> None:
    conn = get_conn(db_path)
    row = conn.execute("SELECT part_id, supplier_id, status, quantity FROM requests WHERE id = ?", (req_id,)).fetchone()
    if next_status == "Cancelled" and row and row["part_id"] and row["status"] != "Cancelled":
        conn.execute("UPDATE parts SET quantity = quantity + ? WHERE id = ?", (max(1, row["quantity"] or 1), row["part_id"]))
    if next_status == "Packing Now" and row and row["part_id"]:
        conn.execute("UPDATE parts SET updated_at = ? WHERE id = ?", (datetime.now().strftime("%Y-%m-%d %H:%M"), row["part_id"]))
    if next_status == "Delivered" and row and row["supplier_id"] and row["status"] != "Delivered":
        conn.execute(
            "UPDATE suppliers SET trust_deliveries = trust_deliveries + 1, total_orders = total_orders + 1 WHERE id = ?",
            (row["supplier_id"],),
        )
    elif next_status == "Cancelled" and row and row["supplier_id"] and row["status"] != "Cancelled":
        conn.execute("UPDATE suppliers SET total_orders = total_orders + 1 WHERE id = ?", (row["supplier_id"],))
    conn.execute("UPDATE requests SET status = ? WHERE id = ?", (next_status, req_id))
    conn.commit()
    conn.close()


def accept_broadcast_offer(req_id: int, reply_id: int, db_path: Optional[str] = None) -> None:
    conn = get_conn(db_path)
    rep = conn.execute("SELECT * FROM broadcast_replies WHERE id = ? AND request_id = ?", (reply_id, req_id)).fetchone()
    if rep:
        sup = conn.execute("SELECT id FROM suppliers WHERE name = ?", (rep["supplier_name"],)).fetchone()
        sup_id = sup["id"] if sup else None
        conn.execute(
            """
            UPDATE requests
            SET supplier_id = ?, mode = ?, unit_price_inr = ?, eta_minutes = ?, status = 'Packing Now'
            WHERE id = ?
            """,
            (sup_id, rep["offer_mode"], rep["price_inr"], rep["eta_minutes"], req_id),
        )
    conn.commit()
    conn.close()


def verify_request_photo(req_id: int, photo_data: str = "", db_path: Optional[str] = None) -> None:
    conn = get_conn(db_path)
    if photo_data:
        conn.execute("UPDATE requests SET photo_verified = 1, photo_data = ? WHERE id = ?", (photo_data, req_id))
    else:
        conn.execute("UPDATE requests SET photo_verified = 1 WHERE id = ?", (req_id,))
    conn.commit()
    conn.close()


def update_part_stock(part_id: int, quantity: Optional[int] = None, price_inr: Optional[int] = None, db_path: Optional[str] = None) -> None:
    conn = get_conn(db_path)
    if quantity is not None:
        conn.execute("UPDATE parts SET quantity = MAX(0, ?) WHERE id = ?", (quantity, part_id))
    if price_inr is not None:
        conn.execute("UPDATE parts SET price_inr = MAX(0, ?) WHERE id = ?", (price_inr, part_id))
    conn.commit()
    conn.close()


def add_broadcast_reply(
    req_id: int,
    supplier_name: str,
    zone: str,
    phone: str,
    offer_mode: str,
    price_inr: int,
    eta_minutes: int,
    note: str,
    db_path: Optional[str] = None,
) -> int:
    conn = get_conn(db_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cur = conn.execute(
        """
        INSERT INTO broadcast_replies (request_id, supplier_name, zone, phone, offer_mode, price_inr, eta_minutes, note, created_at)
        VALUES (?,?,?,?,?,?,?,?,?)
        """,
        (req_id, supplier_name, zone, phone, offer_mode, price_inr, eta_minutes, note, now),
    )
    reply_id = cur.lastrowid
    conn.execute("UPDATE requests SET status = 'Offer Received' WHERE id = ? AND status = 'Broadcast Sent'", (req_id,))
    # Refresh supplier's matching parts freshness immediately on live quote confirmation
    sup = conn.execute("SELECT id FROM suppliers WHERE name = ?", (supplier_name,)).fetchone()
    if sup:
        conn.execute("UPDATE parts SET updated_at = ? WHERE supplier_id = ?", (now, sup["id"]))
    conn.commit()
    conn.close()
    return reply_id


def get_dashboard_state(db_path: Optional[str] = None) -> Dict:
    conn = get_conn(db_path)
    suppliers = [dict(r) for r in conn.execute("SELECT * FROM suppliers ORDER BY id").fetchall()]
    requests = [
        dict(r)
        for r in conn.execute(
            """
            SELECT r.*, s.name AS supplier_name, s.zone AS supplier_zone, s.phone AS supplier_phone,
                   p.part_name, p.part_code
            FROM requests r
            LEFT JOIN suppliers s ON r.supplier_id = s.id
            LEFT JOIN parts p ON r.part_id = p.id
            ORDER BY r.id DESC
            """
        ).fetchall()
    ]
    replies = [dict(r) for r in conn.execute("SELECT * FROM broadcast_replies ORDER BY id DESC").fetchall()]
    parts_count = conn.execute("SELECT COUNT(*) FROM parts WHERE quantity > 0").fetchone()[0]
    conn.close()

    replies_by_req: Dict[int, List[Dict]] = {}
    for rep in replies:
        replies_by_req.setdefault(rep["request_id"], []).append(rep)
    for req in requests:
        req["replies"] = replies_by_req.get(req["id"], [])

    delivered = [r for r in requests if r["status"] == "Delivered"]
    downtime_saved_inr = sum(r["downtime_cost_hr"] * 6 for r in delivered)
    shop_earnings_inr = sum((r["unit_price_inr"] or 0) for r in requests if r["status"] in ("Packing Now", "Runner Dispatched", "Delivered"))
    avg_eta = round(sum(r["eta_minutes"] for r in requests) / len(requests), 1) if requests else 16.0

    return {
        "suppliers": suppliers,
        "requests": requests,
        "metrics": {
            "active_parts": parts_count,
            "suppliers_count": len(suppliers),
            "requests_count": len(requests),
            "delivered_count": len(delivered),
            "downtime_saved_inr": downtime_saved_inr,
            "shop_earnings_inr": shop_earnings_inr,
            "avg_eta_minutes": avg_eta,
        },
    }


def register_supplier(
    name: str,
    zone: str,
    phone: str,
    supplier_type: str = "Dealer",
    address: str = "",
    db_path: Optional[str] = None,
) -> int:
    conn = get_conn(db_path)
    lat, lon = ZONE_COORDS.get(zone, ZONE_COORDS["Hingna MIDC"])
    cur = conn.execute(
        """
        INSERT INTO suppliers (name, supplier_type, zone, address, phone, lat, lon, lends_parts, verified, night_open, trust_deliveries)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """,
        (name, supplier_type, zone, address or f"Main Road, {zone}", phone, lat, lon, 1 if supplier_type == "Peer Factory" else 0, 1, 1 if supplier_type == "Peer Factory" else 0, 1),
    )
    sid = cur.lastrowid
    conn.commit()
    conn.close()
    return sid


def get_supplier_parts(supplier_id: int, db_path: Optional[str] = None) -> List[Dict]:
    conn = get_conn(db_path)
    rows = conn.execute(
        "SELECT * FROM parts WHERE supplier_id = ? ORDER BY id DESC",
        (supplier_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
