# SpareSetu — Implementation Roadmap

- **Phase 1: Database & Messy-Data Normalization Engine** (`db.py`, `matcher.py`)
  - SQLite schema: `suppliers`, `parts`, `requests`, `broadcast_replies`
  - Seed realistic Nagpur industrial ecosystem (Hingna MIDC, MIHAN, Butibori MIDC)
  - Imperfect-data parser + alias/fuzzy matcher + Haversine distance & ETA calculator
- **Phase 2: HTTP API Server** (`server.py`)
  - Endpoints for search, messy stock import, urgent request/reserve/dispatch, status advancement, broadcast pings, supplier quick-replies, and impact metrics
- **Phase 3: Industrial Web UI** (`static/index.html`, `static/app.js`, `static/styles.css`)
  - Tab 1: **Find Part (Line-Down Search)** — Search, filters (`Buy` / `Borrow & Replace`), distance/ETA cards, 1-tap Reserve & Runner Dispatch, Urgent Broadcast
  - Tab 2: **Add Stock (Paper / Excel / WhatsApp)** — Paste or upload messy CSV/register text, live preview of parsed/normalized parts, instant save
  - Tab 3: **Supplier & Dispatch Live Board** — Active runner dispatches, 1-tap supplier quick-reply to urgent pings, Borrow-and-Replace pledge tracker, and Nagpur Impact Metrics
- **Phase 4: End-to-End Verification** (`tests/test_sparesetu.py`)
  - Automated unit + API integration tests + live headless browser / curl probe
