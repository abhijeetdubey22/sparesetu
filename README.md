# SpareSetu — Emergency Spare-Part Bridge (MIDC & MIHAN, Nagpur)

Built by **Team HawkVzon** for **Junction 2027 (Advantage Vidarbha)** — *Problem 2: The Missing Spare Part*.

## What SpareSetu Solves
When a factory machine stops in Hingna MIDC or MIHAN because of a failed bearing, sensor, belt, or valve, the exact part often sits idle 1–2 km away in a local dealer's shop or a neighboring factory's store. SpareSetu bridges that gap in minutes without requiring shops to learn complex ERP software.

## The One Story
> At 11 PM in Hingna MIDC, a ₹410 bearing fails and stops a packaging line (estimated ₹12,000/hr loss). Instead of calling 30 closed shops, the mechanic speaks `"6205 bearing"` into SpareSetu, sees a nearby 24×7 peer factory with a **`Confirmed just now`** freshness tag and **`★ 14/14 On-Time`** reliability ratio (seeded demo data), checks the counter photo, sends the plant's own bike boy (no delivery fee), and generates a digital Gate Pass (`SS-NAG-XXXX`).

## Key Features
- **Imperfect-Data Normalizer (`matcher.py`):** Parses messy WhatsApp messages, paper register shorthand (`brg`, `prox`, `vb`, `4 nos`, `Rs 1,150`, `Rs 0`), and dirty CSVs while **preserving the shopkeeper's original wording** for display (aliases normalized for matching only) and handling dimension aliases (e.g., `25x52x15` → `SKF 6205-2Z`).
- **Zero-Jargon Bilingual UI (`EN / हिंदी`) + Voice Readouts:** Built for non-tech factory mechanics and local shopkeepers with picture-first selection, Mic voice search, **Listen (`सुनें`)** audio readouts, 44px+ touch targets, live polling, and automatic `<html lang>` switching.
- **Freshness & Reliability Loop:** Time-based IST freshness badges (`Confirmed 12m ago` / `Listed 3d ago — confirm first`) refreshed immediately on shopkeeper confirmations/quotes, plus honest `on-time / total` reliability ratios (new self-registered shops start at `0/0` → **`New`** and **`Unverified`**).
- **3 Distance-Based Delivery Modes + Separate Photos:** **My Bike Boy Pickup (no delivery fee)**, **MIDC Runner (₹40 fee)**, or **Shop Delivery** — with ETAs computed server-side from Haversine distance, separate **Factory Broken-Part** and **Shop Counter** photos (manual check; validated JPEG/PNG/WebP served via `/api/photo`), shop **Decline** + 60-minute confirmation auto-cancel, and 1-tap **Digital Gate Pass (`SS-NAG-XXXX`)**.
- **24×7 Night-Shift Peer Lending (`Borrow & Replace`):** Defaults from IST clock hour (20:00–08:00) with a manual override toggle, highlighting nearby open factories willing to lend idle spares with a 48-hour IST return pledge.
- **Night SOS (11 PM Store-Closed Emergency):** Scan a machine QR sticker (`?machine=PACK-LINE-02`) to check **4 places in order** (`1. Emergency Locked Box` → `2. Matching / Substitute Part` → `3. Idle Machine` with Head Engineer approval → `4. Nearby Open 24×7 Factory`), unlock with an **offline-capable Night Supervisor PIN** (cached SHA-256 verification; demo PIN `2407`) or 5-minute Head Engineer escalation, and generate a **Monday Morning Store In-Charge Report & Ready Reorder List**.
- **Judge Impact & Rollout View:** Live Hingna MIDC → MIHAN SEZ → Butibori MIDC cluster breakdown, **estimated** downtime cost calculator (`rate × 6 hrs`), read-only cluster order overview, and **demo view scoping** per device (client-side device ID filters "My Orders" for clean multi-phone demos; not a full auth/access-control boundary).

## System Architecture

```mermaid
flowchart LR
    U1["Factory Owner / Mechanic\n(Mobile-First UI · EN / हिंदी)"] -->|Search / Order / Gate Pass| API["Python REST API\n(app_server.py)"]
    U2["Shopkeeper / Peer Factory\n(Quick Sell / Notebook Paste)"] -->|Upload Messy Stock / Quote| API
    API --> M["Imperfect-Data Normalizer\n& Geo-ETA Matcher (matcher.py)"]
    M -->|Haversine Distance + Aliases| DB[("SQLite DB (WAL · IST)\n(db.py · sparesetu.db)")]
    API --> DB
```

## Run Locally
```bash
python server.py
```
Open `http://127.0.0.1:8000` (zero external dependencies; requires Python 3.10+).

## Deploy
- **Vercel:** Uses `pyproject.toml` (`[tool.vercel] entrypoint = "app_server:handler"`). Note: Vercel's `/tmp/sparesetu.db` is **ephemeral** across cold starts and serverless instances; for production persistence, connect **Turso**, **Neon**, or **Supabase**.
- **Render / Railway:** Uses `Procfile` (`web: python server.py`) and reads `PORT` automatically. Attach a persistent disk or hosted database so orders survive restarts.

## Run Tests
```bash
python tests/test_sparesetu.py
```
