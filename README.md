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

## Run Locally
```bash
python server.py
```
Open `http://127.0.0.1:8000` (zero external dependencies; requires Python 3.10+).

## Run Tests
```bash
python tests/test_sparesetu.py
```
