# SpareSetu — Requirements Spec (Junction 2027 · Advantage Vidarbha)

## 1. Problem Statement
**The Missing Spare Part (MIDC & MIHAN, Nagpur):**  
Factory production lines stop when a single bearing, sensor, belt, or valve fails. The needed part often sits unused in a nearby factory's store, local dealer, or repair shop a few kilometres away, but there is no fast, trusted way to find and move it—especially since small shops keep stock on paper or basic spreadsheets.

## 2. Core User Personas
1. **Factory Maintenance / Procurement Engineer** (e.g., Hingna MIDC, MIHAN): Needs the exact/compatible part in minutes, not days, to stop hourly production loss.
2. **Local Dealer / Repair Shop / Peer Factory Storekeeper**: Keeps stock in messy Excel/CSV, WhatsApp messages, or paper registers; needs zero-effort stock listing and guaranteed payment or replacement.

## 3. Functional Requirements
- **FR-1: Imperfect Data Ingestion ("Messy Stock Importer"):** Accept dirty CSVs, Excel tab-pastes, or WhatsApp/paper-register text lines (e.g., `"6205 brg 4nos ₹380"`, `"24v pnp prox sensor x2"`) and normalize part codes, categories, quantities, prices, and aliases into SQLite.
- **FR-2: Urgent Part Search & Alias Matching:** Fuzzy + spec-code matching across part numbers, aliases, and categories, ranked by distance (`km`), pickup ETA (`min`) from the requester's industrial zone (Hingna MIDC, MIHAN, Butibori), and match score.
- **FR-3: Dual Fulfillment Modes:**
  - **Buy Now** (from local dealers & repair shops)
  - **Borrow & Replace** (peer-to-peer factory lending with 24–48h replacement pledge)
- **FR-4: Urgent Broadcast Ping + Supplier Quick-Reply:** Broadcast an urgent "Line-Down" request to nearby suppliers when stock isn't listed, and allow suppliers to reply with 1 tap (`In Stock + Price/Loan`).
- **FR-5: Reservation & Runner Dispatch Tracking:** Live status pipeline (`Requested` → `Confirmed & Held` → `Runner Dispatched` → `Delivered`) + real-time **Downtime Saved (₹)** & **Mean Time to Source** metrics.
- **FR-6: Local-Friendly UI:** Clean, high-contrast industrial interface with simple labels (English + optional Hindi/Marathi helper cues), large tap targets, and zero ERP complexity.

## 4. Non-Functional Constraints
- Zero external heavy infrastructure needed to run locally (`Python 3.11` stdlib + `sqlite3` + responsive web SPA).
- Start-small cluster seed: **Hingna MIDC** primary cluster + **MIHAN** & **Butibori** expansion zones.
