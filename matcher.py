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

DELIVERY_OPTIONS: Dict[str, Dict[str, int]] = {
    "Bike Boy Pickup": {"fee": 0, "eta_offset": -2, "min_eta": 8},
    "MIDC Runner": {"fee": 40, "eta_offset": 4, "min_eta": 12},
    "Shop Delivery": {"fee": 0, "eta_offset": 12, "min_eta": 18},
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
    "Valve": ["valve", "solenoid", "pneumatic", "festo", "smc", "nrvs", "ball valve"],
    "Electrical": ["contactor", "relay", "mcb", "schneider", "siemens", "l&t", "fuse", "overload"],
}

PART_EQUIVALENTS = {
    "6205": ["25x52x15", "6205-2z", "6205zz", "6205-2rs", "skf 6205"],
    "6206": ["30x62x16", "6206-2z", "6206-2rs"],
    "6305": ["25x62x17", "6305-2z", "6305-2rs"],
    "b-52": ["b52", "17x1320", "b 52"],
    "24v pnp": ["m12 pnp", "e2b-m12", "24vdc proximity"],
}

_PRICE_NUM_RE = r"(?:\d{1,3}(?:,\d{3})+|\d+)"
_PRICE_RE = re.compile(
    rf"(?:^|[\s,\-|;/])(?:rs\.?|inr|₹)\s*({_PRICE_NUM_RE})(?:\.\d+)?(?=$|[\s,\-|;/])"
    rf"|(?<![\d.,])({_PRICE_NUM_RE})\s*/-(?=$|[\s,\-|;/])",
    re.I,
)
_QTY_RE = re.compile(
    r"(?:^|[\s,\-|;/])(?:qty[:\s]*)?(\d{1,4})\s*(?:nos\.?|pcs\.?|pc\.?|units?|ea\.?)(?=$|[\s,\-|;/])"
    r"|(?:^|[\s,\-|;/])(?<!\d\s)x\s*(\d{1,4})(?!\s*x)(?=$|[\s,\-|;/])",
    re.I,
)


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


def estimate_delivery_eta(distance_km: float, delivery_option: str) -> int:
    """Estimate delivery ETA based on road distance and selected delivery mode."""
    base = estimate_eta_minutes(distance_km)
    cfg = DELIVERY_OPTIONS.get(delivery_option, DELIVERY_OPTIONS["MIDC Runner"])
    return max(cfg["min_eta"], base + cfg["eta_offset"])


def normalize_text(raw: str) -> str:
    """Expand common Indian workshop/storekeeper abbreviations for matching."""
    compact_dims = re.sub(r"(\d)\s*[xX]\s*(\d)", r"\1x\2", raw.lower().strip())
    compact_dims = re.sub(r"(\d)\s*[xX]\s*(\d)", r"\1x\2", compact_dims)
    tokens = re.split(r"[\s,/|]+", compact_dims)
    expanded = [ABBREV_MAP.get(t, t) for t in tokens if t]
    return " ".join(expanded)


def extract_part_code(text: str) -> str:
    """Extract likely alphanumeric model/bearing/belt code from messy text."""
    m = re.search(
        r"\b([a-z]{0,4}\d{3,5}[a-z0-9\-]{0,5}|[abcv]-\d{2,3}|m\d{1,2}\s*(?:pnp|npn)?|dn\d{2})\b",
        text.lower(),
    )
    if m:
        return m.group(1).upper().replace(" ", "")
    return ""


def detect_category(text: str) -> str:
    low = text.lower()
    for cat, kws in CATEGORY_KEYWORDS.items():
        if any(k in low for k in kws):
            return cat
    return "General Spare"


def _clean_display_name(raw_part: str) -> str:
    """Preserve the shopkeeper's original wording without mutating part terms."""
    cleaned = re.sub(r"[-|,;\t]+", " ", raw_part).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = cleaned.strip(" .:/\\")
    if not cleaned:
        return ""
    words = []
    for w in cleaned.split():
        if any(c.isdigit() for c in w) and re.match(r"^[A-Za-z0-9\-xX]+$", w):
            words.append(w.upper() if not re.match(r"^\d+[xX]\d+", w) else w.lower())
        elif w.lower() in ("skf", "fag", "nbc", "pnp", "npn", "mcb", "dc", "ac", "rs", "ss", "ms"):
            words.append(w.upper())
        else:
            words.append(w.capitalize() if w.islower() else w)
    return " ".join(words)


def parse_messy_inventory(raw_text: str) -> List[Dict]:
    """Parse dirty CSV, Excel tab-paste, or WhatsApp/paper register lines into clean part dicts."""
    cleaned = (raw_text or "").strip()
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
            vals = {str(k).strip().lower(): str(v).strip() for k, v in row.items() if k and v is not None}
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
            display_name = _clean_display_name(name) or _title_clean(norm)
            results.append({
                "raw_name": name,
                "part_name": display_name,
                "part_code": code.strip().upper() if code else "",
                "category": detect_category(norm + " " + code),
                "quantity": max(0, qty),
                "price_inr": max(0, price),
                "aliases": _build_aliases(norm, code),
            })
        if results:
            return results

    # Free-form WhatsApp / handwritten register / tab lines without header
    for ln in lines:
        if ln.lower().startswith(("part,", "item,", "sr,", "sl,")):
            continue

        # Extract price (e.g., Rs 1,150, Rs 420, ₹420, ₹0, Rs 5, 420/-)
        price = 0
        pm = _PRICE_RE.search(ln)
        if pm:
            price_token = (pm.group(1) or pm.group(2) or "0").replace(",", "")
            price = int(price_token)
            ln_wo_price = (ln[:pm.start()] + " " + ln[pm.end():]).strip()
        else:
            ln_wo_price = ln

        # Extract qty (e.g., 4 nos, 0 nos, 4 pcs, x4, qty 4)
        qty = 1
        qm = _QTY_RE.search(ln_wo_price)
        if qm:
            qty = int(qm.group(1) or qm.group(2))
            ln_wo_qty = (ln_wo_price[:qm.start()] + " " + ln_wo_price[qm.end():]).strip()
        else:
            ln_wo_qty = ln_wo_price

        # Also handle leftover standalone "qty 0" / "qty: 2" without unit
        if not qm:
            qm2 = re.search(r"(?:^|[\s,\-|;/])qty[:\s]+(\d{1,4})(?=$|[\s,\-|;/])", ln_wo_qty, re.I)
            if qm2:
                qty = int(qm2.group(1))
                ln_wo_qty = (ln_wo_qty[:qm2.start()] + " " + ln_wo_qty[qm2.end():]).strip()
                qm = qm2

        # Fallback: handle headerless "6205 bearing, 4, 420" or "6205 bearing 4 1,150"
        if not pm and not qm:
            tm = re.match(rf"^(.+?)[,\s]+(\d{{1,3}})[,\s]+({_PRICE_NUM_RE})\s*$", ln_wo_qty)
            if tm:
                ln_wo_qty = tm.group(1).strip()
                qty = int(tm.group(2))
                price = int(tm.group(3).replace(",", ""))
        elif pm and not qm:
            # Handle trailing bare qty before price, e.g. "SKF 6205 brg 4 Rs420"
            bm = re.search(r"(?:^|[\s,\-|;/])(\d{1,2})\s*$", ln_wo_qty)
            if bm:
                qty = int(bm.group(1))
                ln_wo_qty = ln_wo_qty[:bm.start()].strip()

        part_display = _clean_display_name(ln_wo_qty)
        if not part_display:
            continue
        norm = normalize_text(part_display)
        code = extract_part_code(part_display)
        results.append({
            "raw_name": ln,
            "part_name": part_display,
            "part_code": code,
            "category": detect_category(norm + " " + code),
            "quantity": max(0, qty),
            "price_inr": max(0, price),
            "aliases": _build_aliases(norm, code),
        })
    return results


def match_part_details(query: str, part: Dict) -> Tuple[int, bool]:
    """Return (0–100 confidence, is_substitute) where is_substitute is True only on alias/dimension equivalence."""
    q_raw = (query or "").strip()
    if not q_raw:
        return 100, False

    q_norm = normalize_text(q_raw)
    q_code = extract_part_code(q_raw).lower()
    p_code = (part.get("part_code") or "").lower().replace(" ", "")
    haystack = f"{part['part_name']} {part['part_code']} {part.get('aliases', '')} {part['category']}".lower()
    hay_norm = normalize_text(haystack)

    score = 0
    is_substitute = False

    exact_code_hit = bool(q_code and p_code and (q_code == p_code or q_code in p_code))
    if q_code and q_code in hay_norm.replace(" ", ""):
        score = max(score, 96)
    if q_norm and q_norm in hay_norm:
        score = max(score, 94)

    # Check known industrial dimension/spec equivalents
    for base, eqs in PART_EQUIVALENTS.items():
        q_has_base = bool(re.search(rf"\b{re.escape(base)}\b", q_norm))
        q_matched_eq = [e for e in eqs if e in q_norm]
        p_has_equiv = bool(re.search(rf"\b{re.escape(base)}\b", hay_norm)) or any(e in hay_norm for e in eqs)
        if (q_has_base or q_matched_eq) and p_has_equiv:
            score = max(score, 91)
            # Mark as substitute only when a specific dimension/equivalent alias matched
            # (e.g., "25x52x15" -> "6205-2Z", or "6205-2rs" -> "6205-2Z"), not exact code or generic word.
            if not exact_code_hit and (q_matched_eq or (q_code and p_code and q_code != p_code)):
                is_substitute = True

    q_tokens = [t for t in q_norm.split() if len(t) >= 2]
    if q_tokens:
        hits = sum(1 for t in q_tokens if t in hay_norm)
        token_score = int(round((hits / len(q_tokens)) * 84))
        score = max(score, token_score)

    seq = int(round(SequenceMatcher(None, q_norm, normalize_text(part["part_name"])).ratio() * 80))
    return min(100, max(score, seq)), is_substitute


def score_part_match(query: str, part: Dict) -> int:
    """Return 0–100 match confidence between user query and stored part."""
    score, _ = match_part_details(query, part)
    return score


def _parse_int(val: str, default: int = 0) -> int:
    cleaned = str(val).replace(",", "")
    m = re.search(r"\d+", cleaned)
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
    c_low = (code or "").lower()
    for base, eqs in PART_EQUIVALENTS.items():
        if base in c_low or base in norm:
            aliases.extend(eqs)
    return ", ".join(dict.fromkeys(a for a in aliases if a))
