# SpareSetu — Emergency Spare-Part Bridge (MIDC & MIHAN, Nagpur)

Built by **Team HawkVzon** for **Junction 2027 (Advantage Vidarbha)** — *Problem 2: The Missing Spare Part*.

## What SpareSetu Solves
When a factory machine stops in Hingna MIDC or MIHAN because of a failed bearing, sensor, belt, or valve, the exact part often sits idle 1–2 km away in a local dealer's shop or a neighboring factory's store. SpareSetu bridges that gap in minutes without requiring shops to learn complex ERP software.

## Key Features
- **Imperfect-Data Normalizer (`matcher.py`):** Parses messy WhatsApp messages, paper register shorthand (`brg`, `prox`, `vb`, `4 nos`, `Rs 420`), and dirty CSVs into clean searchable inventory with dimension aliases (e.g., `25x52x15` → `SKF 6205-2Z`).
- **Zero-Jargon Bilingual UI (`EN / हिंदी`) + Voice Readouts:** Built for non-tech factory mechanics and local shopkeepers with picture-first selection, Mic voice search, and **Listen (`सुनें`)** audio readouts.
- **3 Delivery Modes + Counter Photo Check:** Choose **My Bike Boy Pickup (`₹0`, ~8 min)**, **MIDC Runner (`₹40`, ~18 min)**, or **Shop Delivery (~28 min)**, with real counter photo verification and 1-tap **Digital Gate Pass (`SS-NAG-XXXX`)**.
- **24×7 Night-Shift Peer Lending (`Borrow & Replace`):** When dealer shops close after 8 PM, SpareSetu highlights nearby open factories willing to lend idle spares with a 48-hour return pledge.
- **Judge Impact & Rollout View:** Live Hingna MIDC → MIHAN SEZ → Butibori MIDC cluster breakdown, downtime cost saved (`₹`), and interactive messy-data parser tester.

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

## Run Tests
```bash
python tests/test_sparesetu.py
```
