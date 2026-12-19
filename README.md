# SpareSetu — Emergency Spare-Part Bridge (MIDC & MIHAN, Nagpur)

Built by **Team HawkVzon** for **Junction 2027 (Advantage Vidarbha)** — *Problem 2: The Missing Spare Part*.

## What SpareSetu Solves
When a factory machine stops in Hingna MIDC or MIHAN because of a failed bearing, sensor, belt, or valve, the exact part often sits idle 1–2 km away in a local dealer's shop or a neighboring factory's store. SpareSetu bridges that gap in minutes without requiring shops to learn complex ERP software.

## The One Story
> At 11 PM in Hingna MIDC, a ₹410 bearing fails and stops a packaging line (estimated ₹12,000/hr loss). Instead of calling 30 closed shops, the mechanic speaks `"6205 bearing"` into SpareSetu, sees a nearby 24×7 peer factory with a **`Confirmed just now`** freshness tag and **`★ 14/14 On-Time`** reliability ratio, confirms via counter photo, sends the plant's own bike boy (no delivery fee), and generates a digital Gate Pass (`SS-NAG-XXXX`).

## Key Features
- **Imperfect-Data Normalizer (`matcher.py`):** Parses messy WhatsApp messages, paper register shorthand (`brg`, `prox`, `vb`, `4 nos`, `Rs 420`), and dirty CSVs into clean searchable inventory with dimension aliases (e.g., `25x52x15` → `SKF 6205-2Z`).
- **Zero-Jargon Bilingual UI (`EN / हिंदी`) + Voice Readouts:** Built for non-tech factory mechanics and local shopkeepers with picture-first selection, Mic voice search, and **Listen (`सुनें`)** audio readouts.
- **Freshness & Reliability Loop:** Time-based freshness badges (`Confirmed 12m ago` / `Listed 3d ago — confirm first`) refreshed immediately on shopkeeper quote replies, plus `on-time / total` reliability ratios (seeded demo data).
- **3 Delivery Modes + Counter Photo Check:** **My Bike Boy Pickup (no delivery fee, Est. ~8m)**, **MIDC Runner (Est. ₹40, ~18m)**, or **Shop Delivery (Est. ~28m)**, with real counter photo verification and 1-tap **Digital Gate Pass (`SS-NAG-XXXX`)**.
- **24×7 Night-Shift Peer Lending (`Borrow & Replace`):** When dealer shops close after 8 PM, SpareSetu highlights nearby open factories willing to lend idle spares with a 48-hour return pledge.
- **Judge Impact & Rollout View:** Live Hingna MIDC → MIHAN SEZ → Butibori MIDC cluster breakdown, downtime cost calculator (`₹/hr`), and interactive messy-data parser tester.

## System Architecture

```mermaid
flowchart LR
    U1["Factory Owner / Mechanic\n(Mobile-First UI · EN / हिंदी)"] -->|Search / Order / Gate Pass| API["Python REST API\n(server.py)"]
    U2["Shopkeeper / Peer Factory\n(Quick Sell / Notebook Paste)"] -->|Upload Messy Stock / Quote| API
    API --> M["Imperfect-Data Normalizer\n& Geo-ETA Matcher (matcher.py)"]
    M -->|Haversine Distance + Aliases| DB[("SQLite DB\n(db.py · sparesetu.db)")]
    API --> DB
```

## Emergency Spare-Part Flowchart

```mermaid
flowchart TD
    A["Machine Stops at MIDC / MIHAN Factory"] --> B["Step 1: Tap Part Picture, Speak, or Type Name"]
    B --> C{"Stock Listed Nearby?"}
    C -->|Yes| D["Ranked by Cost, Distance & ETA\n(+ Same-Size Substitutes & 24x7 Night Factories)"]
    C -->|No| E["Send Urgent Broadcast to Nearby Shops"]
    E --> F["Shopkeeper Replies with ₹ Quote"]
    F --> G["Factory Accepts Offer"]
    D --> H["Pick Delivery: Bike Boy (8m) / Runner (18m) / Shop (28m)"]
    G --> H
    H --> I["Shopkeeper Sends Real Counter Photo Check"]
    I --> J["Digital Gate Pass (SS-NAG-XXXX) & ₹ Downtime Saved"]
```

## Run Locally
```bash
python server.py
```
Open `http://127.0.0.1:8000` (zero external dependencies; requires Python 3.10+).

## Deploy
- **Vercel:** Import `abhijeetdubey22/sparesetu` on [vercel.com/new](https://vercel.com/new) (Framework Preset: **Other**). Frontend assets in `public/` are served from Vercel CDN, and `/api/*` routes through `vercel.json` to `api/index.py` (using `/tmp/sparesetu.db`, ephemeral on serverless; for production persistence, connect **Turso**, **Neon**, or **Supabase**).
- **Render / Railway:** Uses `Procfile` (`web: python server.py`) and reads `PORT` automatically.

## Run Tests
```bash
python tests/test_sparesetu.py
```
