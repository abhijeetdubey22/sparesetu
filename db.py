"""SQLite persistence and Nagpur MIDC/MIHAN seed data for SpareSetu."""
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from matcher import (
    DELIVERY_OPTIONS,
    ZONE_COORDS,
    estimate_delivery_eta,
    estimate_eta_minutes,
    haversine_km,
    match_part_details,
)

IST = timezone(timedelta(hours=5, minutes=30))
CONFIRM_TIMEOUT_MINUTES = 60

ALLOWED_TRANSITIONS = {
    "Waiting Shop Confirmation": {"Packing Now", "Declined", "Cancelled"},
    "Broadcast Sent": {"Cancelled"},
    "Offer Received": {"Cancelled"},
    "Packing Now": {"Runner Dispatched", "Delivered", "Cancelled"},
    "Runner Dispatched": {"Delivered", "Cancelled"},
    "Delivered": set(),
    "Declined": set(),
    "Cancelled": set(),
}
VALID_STATUSES = set(ALLOWED_TRANSITIONS.keys()) | {"Offer Received"}


class ConflictError(ValueError):
    """Raised on stock conflicts or illegal request state transitions (HTTP 409)."""


def _default_db_path() -> str:
    # NOTE: On Vercel serverless, /tmp is writable but ephemeral across cold starts.
    # For production persistence, swap sqlite3 for Turso (libSQL), Neon Postgres, or Supabase.
    if os.environ.get("VERCEL"):
        return "/tmp/sparesetu.db"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "sparesetu.db")


DB_PATH = _default_db_path()


def now_ist() -> datetime:
    return datetime.now(IST)


def format_ist(dt: Optional[datetime] = None) -> str:
    return (dt or now_ist()).strftime("%Y-%m-%d %H:%M")


def _format_freshness(updated_at: str) -> str:
    try:
        dt = datetime.strptime(str(updated_at)[:16], "%Y-%m-%d %H:%M").replace(tzinfo=IST)
        mins = max(0, int((now_ist() - dt).total_seconds() // 60))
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
    conn = sqlite3.connect(db_path or DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    try:
        conn.execute("PRAGMA journal_mode = WAL")
    except sqlite3.Error:
        pass
    return conn


def init_db(db_path: Optional[str] = None, seed: bool = True) -> None:
    conn = get_conn(db_path)
    try:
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
                verified INTEGER NOT NULL DEFAULT 0,
                night_open INTEGER NOT NULL DEFAULT 0,
                trust_deliveries INTEGER NOT NULL DEFAULT 0,
                total_orders INTEGER NOT NULL DEFAULT 0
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
                client_id TEXT NOT NULL DEFAULT '',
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
                broken_photo_data TEXT NOT NULL DEFAULT '',
                counter_photo_data TEXT NOT NULL DEFAULT '',
                return_due TEXT NOT NULL DEFAULT '',
                expires_at TEXT NOT NULL DEFAULT '',
                gate_pass_code TEXT NOT NULL DEFAULT '',
            lockbox_pin TEXT NOT NULL DEFAULT '',
            escalated_supervisor INTEGER NOT NULL DEFAULT 0,
                urgency TEXT NOT NULL DEFAULT 'LINE_DOWN',
                downtime_cost_hr INTEGER NOT NULL DEFAULT 12000,
                eta_minutes INTEGER NOT NULL DEFAULT 20,
                status TEXT NOT NULL DEFAULT 'Waiting Shop Confirmation',
                created_at TEXT NOT NULL,
                FOREIGN KEY (part_id) REFERENCES parts(id),
                FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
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
        _ensure_column(conn, "suppliers", "trust_deliveries", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "suppliers", "total_orders", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "requests", "client_id", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "requests", "delivery_option", "TEXT NOT NULL DEFAULT 'MIDC Runner'")
        _ensure_column(conn, "requests", "delivery_fee_inr", "INTEGER NOT NULL DEFAULT 40")
        _ensure_column(conn, "requests", "unit_price_inr", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "requests", "quantity", "INTEGER NOT NULL DEFAULT 1")
        _ensure_column(conn, "requests", "photo_verified", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "requests", "photo_data", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "requests", "broken_photo_data", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "requests", "counter_photo_data", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "requests", "return_due", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "requests", "expires_at", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "requests", "gate_pass_code", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "requests", "lockbox_pin", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "requests", "escalated_supervisor", "INTEGER NOT NULL DEFAULT 0")
        conn.commit()

        if seed:
            count = cur.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
            if count == 0:
                _seed_nagpur_ecosystem(conn)
            elif cur.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 0:
                conn.execute(
                    """
                    INSERT INTO requests (
                        client_id, requester_factory, requester_zone, part_query, part_id, supplier_id,
                        mode, delivery_option, delivery_fee_inr, unit_price_inr, quantity,
                        photo_verified, gate_pass_code, urgency, downtime_cost_hr, eta_minutes, status, created_at
                    )
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        "demo-seed",
                        "Hingna Packaging Pvt Ltd (Hingna MIDC)", "Hingna MIDC",
                        "SKF 6205-2Z Deep Groove Ball Bearing", 1, 1,
                        "Buy", "MIDC Runner", 40, 410, 1,
                        0, "SS-NAG-1001", "LINE_DOWN", 12000, 16, "Delivered",
                        format_ist(),
                    ),
                )
                conn.commit()
    finally:
        conn.close()


def _ensure_column(conn: sqlite3.Connection, table: str, col: str, col_def: str) -> None:
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if col not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")


def _seed_nagpur_ecosystem(conn: sqlite3.Connection) -> None:
    now = format_ist()
    suppliers = [
        ("Vidarbha Bearing & Mill Stores", "Dealer", "Hingna MIDC", "Plot J-14, Hingna MIDC", "+91-98230-11401", 21.1135, 78.9968, 0, 1, 0, 28, 29),
        ("Mahalaxmi Industrial Spares", "Dealer", "Hingna MIDC", "Near T-Point, Hingna Road", "+91-98230-22109", 21.1180, 79.0021, 0, 1, 0, 19, 20),
        ("Orange City Pneumatics & Valves", "Dealer", "Hingna MIDC", "E-28, Hingna MIDC", "+91-98230-44510", 21.1062, 78.9895, 0, 1, 0, 15, 16),
        ("Sahyadri Auto-Tech & Packaging", "Peer Factory", "Hingna MIDC", "F-42, Hingna MIDC", "+91-98230-77820", 21.1095, 78.9922, 1, 1, 1, 14, 14),
        ("Nagpur Precision Works", "Repair Shop", "Wadi", "Amravati Road, Wadi", "+91-98230-55912", 21.1485, 78.9975, 0, 1, 0, 11, 12),
        ("Vidarbha Agro-Pack Unit 2", "Peer Factory", "MIHAN SEZ", "Sector 4, MIHAN", "+91-98230-88134", 21.0575, 79.0462, 1, 1, 1, 9, 9),
        ("Deccan Automation & Sensors", "Dealer", "MIHAN SEZ", "Central Facility, MIHAN", "+91-98230-99041", 21.0532, 79.0510, 0, 1, 0, 22, 23),
        ("Butibori Mill & Belt House", "Dealer", "Butibori MIDC", "A-19, Butibori MIDC", "+91-98230-66320", 20.9240, 78.9970, 0, 1, 0, 17, 18),
    ]
    conn.executemany(
        """
        INSERT INTO suppliers (
            name, supplier_type, zone, address, phone, lat, lon,
            lends_parts, verified, night_open, trust_deliveries, total_orders
        )
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        suppliers,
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
        """
        INSERT INTO parts (
            supplier_id, part_name, part_code, category, aliases,
            quantity, price_inr, fulfillment_mode, source_format, updated_at
        )
        VALUES (?,?,?,?,?,?,?,?,?,?)
        """,
        parts,
    )
    conn.execute(
        """
        INSERT INTO requests (
            client_id, requester_factory, requester_zone, part_query, part_id, supplier_id,
            mode, delivery_option, delivery_fee_inr, unit_price_inr, quantity,
            photo_verified, gate_pass_code, urgency, downtime_cost_hr, eta_minutes, status, created_at
        )
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            "demo-seed",
            "Hingna Packaging Pvt Ltd (Hingna MIDC)", "Hingna MIDC",
            "SKF 6205-2Z Deep Groove Ball Bearing", 1, 1,
            "Buy", "MIDC Runner", 40, 410, 1,
            0, "SS-NAG-1001", "LINE_DOWN", 12000, 16, "Delivered", now,
        ),
    )
    conn.commit()


def _expire_stale_requests(conn: sqlite3.Connection) -> int:
    """Auto-cancel Waiting Shop Confirmation orders whose confirmation window has passed and restore stock."""
    now_str = format_ist()
    rows = conn.execute(
        """
        SELECT id, part_id, quantity
        FROM requests
        WHERE status = 'Waiting Shop Confirmation'
          AND expires_at != ''
          AND expires_at < ?
        """,
        (now_str,),
    ).fetchall()
    if not rows:
        return 0
    for row in rows:
        updated = conn.execute(
            "UPDATE requests SET status = 'Cancelled' WHERE id = ? AND status = 'Waiting Shop Confirmation'",
            (row["id"],),
        ).rowcount
        if updated and row["part_id"]:
            conn.execute(
                "UPDATE parts SET quantity = quantity + ? WHERE id = ?",
                (max(1, row["quantity"] or 1), row["part_id"]),
            )
    conn.commit()
    return len(rows)


def search_parts(
    query: str,
    requester_zone: str = "Hingna MIDC",
    mode_filter: str = "ALL",
    night_shift: bool = False,
    db_path: Optional[str] = None,
) -> List[Dict]:
    conn = get_conn(db_path)
    try:
        _expire_stale_requests(conn)
        rows = conn.execute(
            """
            SELECT p.*, s.name AS supplier_name, s.supplier_type, s.zone AS supplier_zone,
                   s.address, s.phone, s.lat, s.lon, s.night_open, s.verified,
                   s.trust_deliveries, s.total_orders
            FROM parts p
            JOIN suppliers s ON p.supplier_id = s.id
            WHERE p.quantity > 0
            """
        ).fetchall()
    finally:
        conn.close()

    r_lat, r_lon = ZONE_COORDS.get(requester_zone, ZONE_COORDS["Hingna MIDC"])
    matches: List[Dict] = []
    for row in rows:
        item = dict(row)
        if mode_filter != "ALL" and item["fulfillment_mode"] != mode_filter:
            continue
        conf, is_sub = match_part_details(query, item)
        if query.strip() and conf < 58:
            continue
        dist = haversine_km(r_lat, r_lon, item["lat"], item["lon"])
        eta = estimate_eta_minutes(dist)
        item["match_confidence"] = conf
        item["distance_km"] = dist
        item["eta_minutes"] = eta
        item["delivery_etas"] = {
            opt: estimate_delivery_eta(dist, opt) for opt in DELIVERY_OPTIONS
        }
        item["is_open_now"] = bool(item["night_open"]) if night_shift else True
        item["is_substitute"] = bool(is_sub)
        item["freshness_label"] = _format_freshness(item.get("updated_at", ""))
        matches.append(item)

    matches.sort(
        key=lambda x: (
            not x["is_open_now"],
            -x["match_confidence"],
            x["eta_minutes"],
            x["distance_km"],
            x["price_inr"],
        )
    )
    return matches


def add_supplier_parts(
    supplier_id: int,
    parsed_parts: List[Dict],
    fulfillment_mode: str = "Buy",
    source_format: str = "Notebook/WhatsApp",
    db_path: Optional[str] = None,
) -> Dict[str, int]:
    if fulfillment_mode not in ("Buy", "Borrow & Replace", "Both"):
        raise ValueError("Invalid fulfillment mode")

    conn = get_conn(db_path)
    try:
        sup = conn.execute("SELECT id FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
        if not sup:
            raise ValueError("Unknown supplier_id")

        now = format_ist()
        inserted = 0
        updated = 0
        for p in parsed_parts:
            part_name = (p.get("part_name") or "").strip()
            part_code = (p.get("part_code") or "").strip()
            if not part_name:
                continue
            qty = max(0, int(p.get("quantity", 0)))
            price = max(0, int(p.get("price_inr", 0)))

            # Deduplicate by (supplier_id, part_code) when code exists, else by (supplier_id, LOWER(part_name))
            existing = None
            if part_code:
                existing = conn.execute(
                    "SELECT id, price_inr FROM parts WHERE supplier_id = ? AND LOWER(part_code) = LOWER(?)",
                    (supplier_id, part_code),
                ).fetchone()
            if not existing:
                existing = conn.execute(
                    "SELECT id, price_inr FROM parts WHERE supplier_id = ? AND LOWER(part_name) = LOWER(?)",
                    (supplier_id, part_name),
                ).fetchone()

            if existing:
                next_price = price if price > 0 else existing["price_inr"]
                conn.execute(
                    """
                    UPDATE parts
                    SET part_name = ?, quantity = ?, price_inr = ?, fulfillment_mode = ?,
                        source_format = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (part_name, qty, next_price, fulfillment_mode, source_format, now, existing["id"]),
                )
                updated += 1
            else:
                conn.execute(
                    """
                    INSERT INTO parts (
                        supplier_id, part_name, part_code, category, aliases,
                        quantity, price_inr, fulfillment_mode, source_format, updated_at
                    )
                    VALUES (?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        supplier_id,
                        part_name,
                        part_code,
                        p.get("category", "General Spare"),
                        p.get("aliases", ""),
                        qty,
                        price,
                        fulfillment_mode,
                        source_format,
                        now,
                    ),
                )
                inserted += 1
        conn.commit()
        return {"inserted": inserted, "updated": updated, "total": inserted + updated}
    finally:
        conn.close()


def create_request(
    requester_factory: str,
    requester_zone: str,
    part_query: str,
    part_id: Optional[int],
    supplier_id: Optional[int] = None,
    mode: str = "Buy",
    downtime_cost_hr: int = 12000,
    delivery_option: str = "MIDC Runner",
    quantity: int = 1,
    broken_photo_data: str = "",
    client_id: str = "",
    db_path: Optional[str] = None,
) -> int:
    if delivery_option not in DELIVERY_OPTIONS:
        raise ValueError("Invalid delivery option")
    if requester_zone not in ZONE_COORDS:
        raise ValueError("Unknown industrial zone")
    qty = int(quantity)
    if qty < 1 or qty > 1000:
        raise ValueError("Quantity must be between 1 and 1000")
    safe_downtime = max(1000, min(500000, int(downtime_cost_hr)))

    conn = get_conn(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        _expire_stale_requests(conn)
        now_dt = now_ist()
        now = format_ist(now_dt)

        if part_id is not None:
            part_row = conn.execute(
                """
                SELECT p.id, p.supplier_id, p.part_name, p.quantity, p.price_inr,
                       p.fulfillment_mode, s.lat, s.lon
                FROM parts p
                JOIN suppliers s ON p.supplier_id = s.id
                WHERE p.id = ?
                """,
                (int(part_id),),
            ).fetchone()
            if not part_row:
                raise LookupError("Part not found")
            if qty > part_row["quantity"]:
                raise ConflictError(f"Only {part_row['quantity']} in stock")

            resolved_supplier_id = part_row["supplier_id"]
            resolved_mode = part_row["fulfillment_mode"]
            if resolved_mode == "Both":
                resolved_mode = mode if mode in ("Buy", "Borrow & Replace") else "Buy"
            resolved_price = 0 if resolved_mode == "Borrow & Replace" else int(part_row["price_inr"])
            if resolved_mode == "Buy" and resolved_price <= 0:
                raise ConflictError("Price on call — please call the shop to confirm the price")
            resolved_query = part_query.strip() or part_row["part_name"]
            r_lat, r_lon = ZONE_COORDS[requester_zone]
            dist = haversine_km(r_lat, r_lon, part_row["lat"], part_row["lon"])
            resolved_eta = estimate_delivery_eta(dist, delivery_option)
            resolved_fee = int(DELIVERY_OPTIONS[delivery_option]["fee"])
            return_due = (
                (now_dt + timedelta(hours=48)).strftime("%d %b %Y, %I:%M %p IST")
                if resolved_mode == "Borrow & Replace"
                else ""
            )
            expires_at = format_ist(now_dt + timedelta(minutes=CONFIRM_TIMEOUT_MINUTES))
            status = "Waiting Shop Confirmation"

            dec = conn.execute(
                "UPDATE parts SET quantity = quantity - ? WHERE id = ? AND quantity >= ?",
                (qty, part_row["id"], qty),
            ).rowcount
            if dec != 1:
                raise ConflictError("Insufficient stock available")
        else:
            resolved_supplier_id = None
            resolved_mode = "Urgent Broadcast"
            resolved_price = 0
            resolved_query = (part_query or "Urgent Spare Part Needed").strip()
            resolved_eta = 15
            resolved_fee = 0
            return_due = ""
            expires_at = ""
            status = "Broadcast Sent"

        cur = conn.execute(
            """
            INSERT INTO requests (
                client_id, requester_factory, requester_zone, part_query, part_id, supplier_id,
                mode, delivery_option, delivery_fee_inr, unit_price_inr, quantity,
                broken_photo_data, return_due, expires_at,
                urgency, downtime_cost_hr, eta_minutes, status, created_at
            )
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                (client_id or "")[:64],
                (requester_factory or "Factory").strip()[:120],
                requester_zone,
                resolved_query[:180],
                int(part_id) if part_id is not None else None,
                resolved_supplier_id,
                resolved_mode,
                delivery_option,
                resolved_fee,
                resolved_price,
                qty,
                broken_photo_data,
                return_due,
                expires_at,
                "LINE_DOWN",
                safe_downtime,
                resolved_eta,
                status,
                now,
            ),
        )
        req_id = cur.lastrowid
        gate_pass = f"SS-NAG-{1000 + req_id}"
        conn.execute("UPDATE requests SET gate_pass_code = ? WHERE id = ?", (gate_pass, req_id))
        conn.commit()
        return req_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def advance_request_status(req_id: int, next_status: str, db_path: Optional[str] = None) -> None:
    if next_status not in VALID_STATUSES:
        raise ValueError(f"Invalid status: {next_status}")

    conn = get_conn(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        _expire_stale_requests(conn)
        row = conn.execute(
            "SELECT part_id, supplier_id, status, quantity FROM requests WHERE id = ?",
            (req_id,),
        ).fetchone()
        if not row:
            raise LookupError("Request not found")

        cur_status = row["status"]
        if cur_status == next_status:
            conn.commit()
            return
        allowed = ALLOWED_TRANSITIONS.get(cur_status, set())
        if next_status not in allowed:
            raise ConflictError(f"Cannot transition from '{cur_status}' to '{next_status}'")

        now = format_ist()
        if next_status in ("Cancelled", "Declined") and row["part_id"]:
            conn.execute(
                "UPDATE parts SET quantity = quantity + ? WHERE id = ?",
                (max(1, row["quantity"] or 1), row["part_id"]),
            )
        if next_status == "Packing Now" and row["part_id"]:
            conn.execute("UPDATE parts SET updated_at = ? WHERE id = ?", (now, row["part_id"]))
        if next_status == "Delivered" and row["supplier_id"]:
            conn.execute(
                "UPDATE suppliers SET trust_deliveries = trust_deliveries + 1, total_orders = total_orders + 1 WHERE id = ?",
                (row["supplier_id"],),
            )
        elif next_status == "Declined" and row["supplier_id"]:
            conn.execute(
                "UPDATE suppliers SET total_orders = total_orders + 1 WHERE id = ?",
                (row["supplier_id"],),
            )
        elif next_status == "Cancelled" and cur_status in ("Packing Now", "Runner Dispatched") and row["supplier_id"]:
            conn.execute(
                "UPDATE suppliers SET total_orders = total_orders + 1 WHERE id = ?",
                (row["supplier_id"],),
            )

        conn.execute("UPDATE requests SET status = ?, expires_at = '' WHERE id = ?", (next_status, req_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def accept_broadcast_offer(req_id: int, reply_id: int, db_path: Optional[str] = None) -> None:
    conn = get_conn(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        req = conn.execute("SELECT status FROM requests WHERE id = ?", (req_id,)).fetchone()
        if not req:
            raise LookupError("Request not found")
        if req["status"] not in ("Broadcast Sent", "Offer Received"):
            raise ConflictError(f"Cannot accept offer while status is '{req['status']}'")

        rep = conn.execute(
            "SELECT * FROM broadcast_replies WHERE id = ? AND request_id = ?",
            (reply_id, req_id),
        ).fetchone()
        if not rep:
            raise LookupError("Offer not found for this request")

        sup = conn.execute("SELECT id FROM suppliers WHERE name = ?", (rep["supplier_name"],)).fetchone()
        sup_id = sup["id"] if sup else None
        conn.execute(
            """
            UPDATE requests
            SET supplier_id = ?, mode = ?, unit_price_inr = ?, eta_minutes = ?,
                status = 'Packing Now', expires_at = ''
            WHERE id = ?
            """,
            (sup_id, rep["offer_mode"], rep["price_inr"], rep["eta_minutes"], req_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def verify_request_photo(req_id: int, counter_photo_data: str, db_path: Optional[str] = None) -> None:
    if not counter_photo_data:
        raise ValueError("A valid counter photo (JPEG/PNG/WebP) is required")
    conn = get_conn(db_path)
    try:
        row = conn.execute("SELECT status FROM requests WHERE id = ?", (req_id,)).fetchone()
        if not row:
            raise LookupError("Request not found")
        if row["status"] in ("Cancelled", "Declined"):
            raise ConflictError("Cannot attach photo to a closed request")
        conn.execute(
            "UPDATE requests SET photo_verified = 1, counter_photo_data = ? WHERE id = ?",
            (counter_photo_data, req_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_request_photo(req_id: int, kind: str, db_path: Optional[str] = None) -> Tuple[str, str]:
    """Return (data_url, kind) for the requested photo slot without polluting /api/dashboard."""
    if kind not in ("broken", "counter"):
        raise ValueError("kind must be 'broken' or 'counter'")
    col = "broken_photo_data" if kind == "broken" else "counter_photo_data"
    conn = get_conn(db_path)
    try:
        row = conn.execute(f"SELECT {col} AS pdata, photo_data FROM requests WHERE id = ?", (req_id,)).fetchone()
        if not row:
            raise LookupError("Request not found")
        data = row["pdata"] or ""
        return data, kind
    finally:
        conn.close()


def update_part_stock(
    part_id: int,
    quantity: Optional[int] = None,
    price_inr: Optional[int] = None,
    db_path: Optional[str] = None,
) -> None:
    conn = get_conn(db_path)
    try:
        row = conn.execute("SELECT id FROM parts WHERE id = ?", (part_id,)).fetchone()
        if not row:
            raise LookupError("Part not found")
        now = format_ist()
        if quantity is not None:
            conn.execute(
                "UPDATE parts SET quantity = MAX(0, ?), updated_at = ? WHERE id = ?",
                (int(quantity), now, part_id),
            )
        if price_inr is not None:
            conn.execute(
                "UPDATE parts SET price_inr = MAX(0, ?), updated_at = ? WHERE id = ?",
                (int(price_inr), now, part_id),
            )
        conn.commit()
    finally:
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
    if price_inr < 0:
        raise ValueError("Price cannot be negative")
    if eta_minutes < 1:
        raise ValueError("ETA must be at least 1 minute")
    if offer_mode not in ("Buy", "Borrow & Replace"):
        raise ValueError("Invalid offer mode")

    conn = get_conn(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        req = conn.execute("SELECT status FROM requests WHERE id = ?", (req_id,)).fetchone()
        if not req:
            raise LookupError("Request not found")
        if req["status"] not in ("Broadcast Sent", "Offer Received"):
            raise ConflictError("Broadcast is no longer open for quotes")

        now = format_ist()
        cur = conn.execute(
            """
            INSERT INTO broadcast_replies (
                request_id, supplier_name, zone, phone, offer_mode,
                price_inr, eta_minutes, note, created_at
            )
            VALUES (?,?,?,?,?,?,?,?,?)
            """,
            (
                req_id,
                supplier_name.strip()[:120],
                zone.strip()[:60],
                phone.strip()[:40],
                offer_mode,
                int(price_inr),
                int(eta_minutes),
                note.strip()[:240],
                now,
            ),
        )
        reply_id = cur.lastrowid
        conn.execute(
            "UPDATE requests SET status = 'Offer Received' WHERE id = ? AND status = 'Broadcast Sent'",
            (req_id,),
        )
        sup = conn.execute("SELECT id FROM suppliers WHERE name = ?", (supplier_name,)).fetchone()
        if sup:
            conn.execute("UPDATE parts SET updated_at = ? WHERE supplier_id = ?", (now, sup["id"]))
        conn.commit()
        return reply_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_dashboard_state(client_id: str = "", db_path: Optional[str] = None) -> Dict:
    conn = get_conn(db_path)
    try:
        _expire_stale_requests(conn)
        suppliers = [dict(r) for r in conn.execute("SELECT * FROM suppliers ORDER BY id").fetchall()]
        requests = [
            dict(r)
            for r in conn.execute(
                """
                SELECT r.id, r.client_id, r.requester_factory, r.requester_zone, r.part_query,
                       r.part_id, r.supplier_id, r.mode, r.delivery_option, r.delivery_fee_inr,
                       r.unit_price_inr, r.quantity, r.photo_verified,
                       CASE WHEN r.broken_photo_data != '' THEN 1 ELSE 0 END AS has_broken_photo,
                       CASE WHEN r.counter_photo_data != '' THEN 1 ELSE 0 END AS has_counter_photo,
                       r.return_due, r.expires_at, r.gate_pass_code, r.urgency,
                       r.downtime_cost_hr, r.eta_minutes, r.status, r.created_at,
                       s.name AS supplier_name, s.zone AS supplier_zone, s.phone AS supplier_phone,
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
    finally:
        conn.close()

    replies_by_req: Dict[int, List[Dict]] = {}
    for rep in replies:
        replies_by_req.setdefault(rep["request_id"], []).append(rep)
    for req in requests:
        req["replies"] = replies_by_req.get(req["id"], [])
        req["has_broken_photo"] = bool(req.get("has_broken_photo"))
        req["has_counter_photo"] = bool(req.get("has_counter_photo"))

    my_requests = []
    for req in requests:
        req_cid = req.pop("client_id", "")
        if client_id and req_cid == client_id:
            my_requests.append(req)

    today_ist = now_ist().strftime("%Y-%m-%d")
    delivered = [r for r in requests if r["status"] == "Delivered"]
    downtime_saved_inr = sum(r["downtime_cost_hr"] * 6 for r in delivered)
    shop_earnings_today_inr = sum(
        (r["unit_price_inr"] or 0) * (r["quantity"] or 1)
        for r in requests
        if r["status"] in ("Packing Now", "Runner Dispatched", "Delivered")
        and str(r.get("created_at", "")).startswith(today_ist)
    )
    avg_eta = round(sum(r["eta_minutes"] for r in requests) / len(requests), 1) if requests else 16.0
    verified_count = sum(1 for s in suppliers if s.get("verified"))

    return {
        "suppliers": suppliers,
        "requests": requests,
        "my_requests": my_requests,
        "today_ist": today_ist,
        "ist_hour": now_ist().hour,
        "metrics": {
            "active_parts": parts_count,
            "suppliers_count": len(suppliers),
            "verified_suppliers_count": verified_count,
            "requests_count": len(requests),
            "delivered_count": len(delivered),
            "downtime_saved_inr": downtime_saved_inr,
            "shop_earnings_inr": shop_earnings_today_inr,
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
    if zone not in ZONE_COORDS:
        raise ValueError("Unknown industrial zone")
    if supplier_type not in ("Dealer", "Repair Shop", "Peer Factory"):
        raise ValueError("Invalid supplier type")
    conn = get_conn(db_path)
    try:
        lat, lon = ZONE_COORDS[zone]
        cur = conn.execute(
            """
            INSERT INTO suppliers (
                name, supplier_type, zone, address, phone, lat, lon,
                lends_parts, verified, night_open, trust_deliveries, total_orders
            )
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                name.strip()[:120],
                supplier_type,
                zone,
                (address or f"Main Road, {zone}").strip()[:180],
                phone.strip()[:40],
                lat,
                lon,
                1 if supplier_type == "Peer Factory" else 0,
                0,  # Self-registered shops start unverified
                1 if supplier_type == "Peer Factory" else 0,
                0,  # Honest 0/0 reliability for new shops
                0,
            ),
        )
        sid = cur.lastrowid
        conn.commit()
        return sid
    finally:
        conn.close()


def get_supplier_parts(supplier_id: int, db_path: Optional[str] = None) -> List[Dict]:
    conn = get_conn(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM parts WHERE supplier_id = ? ORDER BY id DESC",
            (supplier_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def escalate_to_supervisor(req_id: int, db_path: Optional[str] = None) -> None:
    conn = get_conn(db_path)
    conn.execute(
        "UPDATE requests SET escalated_supervisor = 1, status = 'Night Supervisor Notified' WHERE id = ?",
        (req_id,),
    )
    conn.commit()
    conn.close()


def get_monday_report(db_path: Optional[str] = None) -> Dict:
    conn = get_conn(db_path)
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT r.*, s.name AS supplier_name
            FROM requests r
            LEFT JOIN suppliers s ON r.supplier_id = s.id
            WHERE r.lockbox_pin != '' OR r.escalated_supervisor = 1 OR r.mode = 'Borrow & Replace'
            ORDER BY r.id DESC
            """
        ).fetchall()
    ]
    conn.close()
    draft_pos = [
        {
            "po_number": f"PO-MON-{2000 + r['id']}",
            "part_query": r["part_query"],
            "quantity": r.get("quantity", 1) or 1,
            "source": r.get("supplier_name") or "Internal Emergency Cabinet",
            "lockbox_pin": r.get("lockbox_pin") or "—",
            "escalated": bool(r.get("escalated_supervisor")),
            "est_cost_inr": (r.get("unit_price_inr") or 420) * (r.get("quantity", 1) or 1),
        }
        for r in rows
    ]
    return {"entries": rows, "draft_pos": draft_pos}
