"""Imperfect-data parser, alias normalizer, and geo-ETA matcher for SpareSetu."""
import csv
import io
import math
import re
from difflib import SequenceMatcher
from typing import Dict, List, Tuple

ZONE_COORDS: Dict[str, Tuple[float, float]] = {
    "Hingna MIDC": (21.1112, 78.9942),
    "MIHAN SEZ": (21.0558, 79.0485),
    "Butibori MIDC": (20.9225, 78.9950),
    "Wadi": (21.1502, 78.9998),
    "Kamptee Road": (21.1865, 79.1190),
}

ABBREV_MAP = {
    "brg": "bearing",
    "brng": "bearing",
    "bg": "bearing",
    "ballbrg": "ball bearing",
    "prox": "proximity sensor",
    "sens": "sensor",
    "sol": "solenoid valve",
    "vlv": "valve",
    "vb": "v-belt",
    "vbelt": "v-belt",
    "belt": "v-belt",
    "cont": "contactor",
    "mcb": "mcb circuit breaker",
    "relay": "relay",
    "seal": "oil seal",
    "cplg": "coupling",
    "pnp": "pnp",
    "npn": "npn",
}

CATEGORY_KEYWORDS = {
    "Bearing": ["bearing", "brg", "skf", "fag", "nbc", "6205", "6206", "6305", "6004", "ucp"],
    "Sensor": ["sensor", "proximity", "prox", "pnp", "npn", "photoelectric", "omron", "sick", "limit switch"],
    "Belt": ["belt", "v-belt", "vbelt", "b-52", "a-48", "timing belt", "fenner", "gates"],
    "Valve": ["valve", "solenoid", "pneumatic", "festo", "smc", "nrvs", "ball valve", "24v"],
    "Electrical": ["contactor", "relay", "mcb", "schneider", "siemens", "l&t", "fuse", "overload"],
}

PART_EQUIVALENTS = {
    "6205": ["25x52x15", "6205-2z", "6205zz", "6205-2rs", "skf 6205"],
    "6206": ["30x62x16", "6206-2z", "6206-2rs"],
    "6305": ["25x62x17", "6305-2z", "6305-2rs"],
    "b-52": ["b52", "17x1320", "b 52"],
    "24v pnp": ["m12 pnp", "e2b-m12", "24vdc proximity"],
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in km between two coordinates."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def estimate_eta_minutes(distance_km: float) -> int:
    """Estimate realistic industrial road pickup/runner ETA in minutes."""
    return max(8, int(round(6 + distance_km * 2.6)))


def normalize_text(raw: str) -> str:
    """Expand common Indian workshop/storekeeper abbreviations."""
    tokens = re.split(r"[\s,/|]+", raw.lower().strip())
    expanded = [ABBREV_MAP.get(t, t) for t in tokens if t]
    return " ".join(expanded)


def extract_part_code(text: str) -> str:
    """Extract likely alphanumeric model/bearing/belt code from messy text."""
    m = re.search(r"\b([a-z]{0,4}\d{3,5}[a-z0-9\-]{0,5}|[abcv]-\d{2,3}|m\d{1,2}\s*(?:pnp|npn)?|dn\d{2})\b", text.lower())
    if m:
        return m.group(1).upper().replace(" ", "")
    return ""


def detect_category(text: str) -> str:
    low = text.lower()
    for cat, kws in CATEGORY_KEYWORDS.items():
        if any(k in low for k in kws):
            return cat
    return "General Spare"


def parse_messy_inventory(raw_text: str) -> List[Dict]:
    """Parse dirty CSV, Excel tab-paste, or WhatsApp/paper register lines into clean part dicts."""
    cleaned = raw_text.strip()
    if not cleaned:
        return []

    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    results: List[Dict] = []

    # Detect if it looks like structured CSV/TSV with a header
    first_low = lines[0].lower()
    is_delimited = ("," in lines[0] or "\t" in lines[0]) and any(
        h in first_low for h in ["part", "item", "name", "qty", "quantity", "price", "code"]
    )

    if is_delimited:
        delimiter = "\t" if "\t" in lines[0] else ","
        reader = csv.DictReader(io.StringIO("\n".join(lines)), delimiter=delimiter)
        for row in reader:
            vals = {str(k).strip().lower(): str(v).strip() for k, v in row.items() if k}
            name = (
                vals.get("part")
                or vals.get("part_name")
                or vals.get("item")
                or vals.get("name")
                or vals.get("description")
                or ""
            )
            if not name:
                continue
            qty_raw = vals.get("qty") or vals.get("quantity") or vals.get("stock") or "1"
            price_raw = vals.get("price") or vals.get("rate") or vals.get("mrp") or "0"
            code = vals.get("code") or vals.get("part_code") or extract_part_code(name)
            qty = _parse_int(qty_raw, default=1)
            price = _parse_int(price_raw, default=0)
            norm = normalize_text(name)
            results.append({
                "raw_name": name,
                "part_name": _title_clean(norm),
                "part_code": code,
                "category": detect_category(norm + " " + code),
                "quantity": max(1, qty),
                "price_inr": max(0, price),
                "aliases": _build_aliases(norm, code),
            })
        if results:
            return results

    # Free-form WhatsApp / handwritten register / tab lines without header
    for ln in lines:
        if ln.lower().startswith(("part,", "item,", "sr,", "sl,")):
            continue
        # Extract price (e.g., Rs 420, ₹420, 420/-)
        price = 0
        pm = re.search(r"(?:rs\.?|inr|₹)\s*(\d{2,6})|(\d{2,6})\s*/-", ln, re.I)
        if pm:
            price = int(pm.group(1) or pm.group(2))
            ln_wo_price = (ln[:pm.start()] + " " + ln[pm.end():]).strip()
        else:
            ln_wo_price = ln

        # Extract qty (e.g., 4 nos, 4 pcs, x4, qty 4)
        qty = 1
        qm = re.search(r"\b(?:qty[:\s]*)?(\d{1,3})\s*(?:nos|pcs|pc|units?|ea)\b|\bx\s*(\d{1,3})\b", ln_wo_price, re.I)
        if qm:
            qty = int(qm.group(1) or qm.group(2))
            ln_wo_qty = (ln_wo_price[:qm.start()] + " " + ln_wo_price[qm.end():]).strip()
        else:
            ln_wo_qty = ln_wo_price

        # Fallback: handle headerless "6205 bearing, 4, 420" or "6205 bearing 4 420"
        if not pm and not qm:
            tm = re.match(r"^(.+?)[,\s]+(\d{1,3})[,\s]+(\d{2,6})\s*$", ln_wo_qty)
            if tm:
                ln_wo_qty = tm.group(1).strip()
                qty = int(tm.group(2))
                price = int(tm.group(3))

        # Split remaining delimiters if any trailing bare number is qty or price
        part_raw = re.sub(r"[-|,;\t]+", " ", ln_wo_qty).strip()
        part_raw = re.sub(r"\s+", " ", part_raw)
        if not part_raw:
            continue
        norm = normalize_text(part_raw)
        code = extract_part_code(part_raw)
        results.append({
            "raw_name": ln,
            "part_name": _title_clean(norm),
            "part_code": code,
            "category": detect_category(norm + " " + code),
            "quantity": max(1, qty),
            "price_inr": max(0, price),
            "aliases": _build_aliases(norm, code),
        })
    return results


def score_part_match(query: str, part: Dict) -> int:
    """Return 0–100 match confidence between user query and stored part."""
    q_norm = normalize_text(query)
    q_code = extract_part_code(query).lower()
    haystack = f"{part['part_name']} {part['part_code']} {part.get('aliases', '')} {part['category']}".lower()
    hay_norm = normalize_text(haystack)

    score = 0
    if q_code and q_code in hay_norm.replace(" ", ""):
        score = max(score, 96)
    if q_norm and q_norm in hay_norm:
        score = max(score, 94)

    # Check known industrial dimension/spec equivalents
    for base, eqs in PART_EQUIVALENTS.items():
        if base in q_norm or any(e in q_norm for e in eqs):
            if base in hay_norm or any(e in hay_norm for e in eqs):
                score = max(score, 91)

    q_tokens = [t for t in q_norm.split() if len(t) >= 2]
    if q_tokens:
        hits = sum(1 for t in q_tokens if t in hay_norm)
        token_score = int(round((hits / len(q_tokens)) * 84))
        score = max(score, token_score)

    seq = int(round(SequenceMatcher(None, q_norm, normalize_text(part["part_name"])).ratio() * 80))
    return min(100, max(score, seq))


def _parse_int(val: str, default: int = 0) -> int:
    m = re.search(r"\d+", str(val))
    return int(m.group(0)) if m else default


def _title_clean(norm: str) -> str:
    words = []
    for w in norm.split():
        if re.match(r"^[a-z0-9\-]+$", w) and any(c.isdigit() for c in w):
            words.append(w.upper())
        elif w in ("skf", "fag", "nbc", "pnp", "npn", "mcb", "dc", "ac"):
            words.append(w.upper())
        else:
            words.append(w.capitalize())
    return " ".join(words)


def _build_aliases(norm: str, code: str) -> str:
    aliases = [norm]
    c_low = code.lower()
    for base, eqs in PART_EQUIVALENTS.items():
        if base in c_low or base in norm:
            aliases.extend(eqs)
    return ", ".join(dict.fromkeys(a for a in aliases if a))
