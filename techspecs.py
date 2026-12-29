"""
Turn 21st Century "Specs" lines into fields of the Kirk The TV Guy "Tech Specs" collection.

Each brand words its specs a little differently, so every field has a few label patterns.
Lines that don't match any field are kept in "notes" so nothing is lost.
To teach it a new label, add a pattern to RULES below.

Author: Alexe Dacurro
"""
from __future__ import annotations

__author__ = "Alexe Dacurro"

import re

TECH_SPECS_COLLECTION = "6ae3f7521a9184230f52514a"

REFRESH_OPTIONS = {  # "Refresh Rate (Hertz)" option field
    50: "214c44791bbb4455c6ccc3cb9d02957d", 60: "f6acff54e490dd66c78366708433db01",
    90: "d600d9cc0bed4d0b2d6aad62f86e9769", 100: "85a06d6bdc223941112944f8bb82cd6c",
    120: "58b691a7d4fdd065b0e2e021313a67a1", 144: "9f8c27a43c003ce3c555b4acf9e37d31",
    165: "33efb6fad537d930591b4214fc80826d", 240: "fabaef4afeb1a6ad203672851649f2e5",
}

# (field slug, label pattern, kind). The label pattern must match the start of the line;
# whatever follows the label (after an optional ":") is the value.
RULES: list[tuple[str, str, str]] = [
    ("screen-size", r"screen (class|size)|diagonal( screen)? size|display size", "inches"),
    ("native-resolution", r"(panel |native |screen |display )?resolution", "text"),
    ("refresh-rate-hertz", r"(native )?(panel )?refresh rate|motion rate", "refresh"),
    ("panel-technology", r"panel( type)?|display type|panel technology", "panel"),
    ("backlight-type", r"backlight( type)?|local dimming type", "text"),
    ("brightness", r"(peak )?(hdr )?brightness|luminance", "text"),
    ("contrast-ratio", r"(native |static )?contrast( ratio)?", "text"),
    ("dynamic-contrast-ratio", r"dynamic contrast( ratio)?", "text"),
    ("color-gamut", r"colou?r (gamut|space|volume)", "text"),
    ("color-depth-of-colors", r"colou?r depth|bit depth|panel bit", "text"),
    ("viewing-angle-h-x-v", r"viewing angle", "text"),
    ("response-time-g-to-g", r"response time", "text"),
    ("aspect-ratio", r"aspect ratio", "text"),
    ("operating-system", r"smart (tv )?platform|operating system|smart tv os|\bos\b|platform", "text"),
    ("built-in-wi-fi", r"(built-in )?wi-?fi|wireless lan|wlan", "bool"),
    ("of-hdmi-in", r"hdmi( inputs?| ports?| in)?", "count"),
    ("of-usb-type-a-in", r"usb( ports?| inputs?| type-?a)?", "count"),
    ("of-rj45-lan-in", r"ethernet|lan|rj-?45", "count"),
    ("of-audio-out", r"(spdif|s/pdif)?\s*(digital audio|optical)( out(put)?)?|audio out(put)?|headphone( out)?", "count"),
    ("built-in-speakers", r"(built-in )?speakers?|audio output power|sound output|system type|speaker system|audio power", "text"),
    ("power-consuption-max", r"power consumption \(?max", "power"),
    ("power-consumption-typ", r"power consumption( \(?typ(ical)?\.?\)?)?|typical power", "power"),
    ("power-consumption-power-off", r"standby power|power consumption \(?(standby|power off)", "power"),
    ("power-supply", r"power supply|power source|voltage|input voltage", "text"),
    ("dimensions-w-x-h-x-d", r"(product|set|tv) (size|dimensions?)[^:]*(w/?o|without) stand|dimensions?[^:]*(w/?o|without) stand", "text"),
    ("weight", r"(product|set|tv) weight[^:]*(w/?o|without) stand|weight[^:]*(w/?o|without) stand", "weight"),
    ("shipping-dimensions-w-x-h-x-d", r"(package|carton|shipping|box) (size|dimensions?)", "text"),
    ("shipping-weight", r"(total )?(package|carton|shipping|gross) weight", "weight"),
    ("vesa-mount", r"vesa( hole)?( pattern| mount)?", "vesa"),
    ("bezel-color", r"bezel colou?r|colou?r( of)? bezel", "text"),
    ("bezel-width", r"bezel width", "text"),
    ("operating-temperature", r"operating temperature", "text"),
    ("operating-humidity", r"operating humidity", "text"),
    ("certifications", r"certifications?|safety|emc", "text"),
    ("warranty", r"warranty(?!\s*info)", "text"),
    ("lifetime", r"(panel )?life ?time|life expectancy", "text"),
    ("operation-hours", r"operation hours|operating hours|usage hours", "text"),
]
# Section headings whose lines are a list of included items
IN_THE_BOX = re.compile(r"^(accessories( \(?included\)?)?|in the box|what'?s in the box|included accessories)$", re.I)

NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "single": 1, "dual": 2}


def _count(value: str) -> int | None:
    v = value.lower().strip()
    m = re.match(r"(\d+)\b(?![.\d])", v)  # "3 (1 x eARC)", "1"
    if m and int(m.group(1)) < 20:
        return int(m.group(1))
    m = re.search(r"(?<![.\d])\b(\d+)\s*x\b", v) or re.search(r"\bx\s*(\d+)\b(?![.\d])", v)  # "4x HDMI", "USB 2.0 x 2"
    if m and int(m.group(1)) > 0:
        return int(m.group(1))
    words = re.findall(r"\b(one|two|three|four|five|six|single|dual)\b", v)  # "One USB 3.0 + One USB 2.0"
    if words:
        return sum(NUMBER_WORDS[w] for w in words)
    ports = re.findall(r"\b(\d+)\s*(?:ports?|inputs?|outputs?)\b", v)
    if ports:
        return sum(int(n) for n in ports)
    nums = re.findall(r"(?<![.\d@])\b(\d+)\b(?![.\d]|\s*(?:k|hz|w)\b)", v)  # "Optical 1"
    return int(nums[-1]) if nums and int(nums[-1]) < 20 else None


def _value(kind: str, label: str, value: str):
    value = value.strip(" :-–\t")
    if not value or value.upper() in ("TBD", "N/A", "NA", "-"):
        return None
    if kind == "inches":
        m = re.search(r"(\d{2,3}(?:\.\d)?)", value)
        return f'{m.group(1)}"' if m else value
    if kind == "refresh":
        m = re.search(r"(\d{2,3})\s*hz", value, re.I) or re.search(r"(\d{2,3})", value)
        hz = int(m.group(1)) if m else None
        return REFRESH_OPTIONS.get(hz)
    if kind == "bool":
        return not re.match(r"(no|none|n/a|not )", value, re.I)
    if kind == "count":
        return _count(value)
    if kind == "weight":
        if "lbs" in label.lower() and re.fullmatch(r"[\d.]+", value):
            return f"{value} lbs"
        return value
    if kind == "vesa":
        m = re.search(r"(\d{2,4})\s*[x×*]\s*(\d{2,4})", value)
        return f"{m.group(1)} x {m.group(2)} mm" if m else value
    if kind == "power":
        return value
    if kind == "panel":
        return re.sub(r"^type\s+", "", value, flags=re.I)
    return value


COMPILED = [(slug, re.compile(rf"^({pat})\b\s*[:\-]?\s*(.*)$", re.I), kind) for slug, pat, kind in RULES]


def parse_specs(specs_text: str) -> tuple[dict, list[str]]:
    """Returns (fields for the Tech Specs collection, lines that matched nothing)."""
    fields: dict = {}
    unmatched: list[str] = []
    box: list[str] = []
    in_box = False
    lines = [l.strip() for l in (specs_text or "").splitlines() if l.strip()]
    for i, line in enumerate(lines):
        if i == 0 and " | " in line:  # product title
            continue
        if line.startswith("*"):  # "* specifications subject to change"
            continue
        is_heading = line.isupper() and len(line) < 60 and ":" not in line
        if is_heading:
            in_box = bool(IN_THE_BOX.match(line.strip()))
            continue
        matched = False
        for slug, rx, kind in COMPILED:
            m = rx.match(line)
            if not m:
                continue
            label, rest = m.group(1), m.group(m.lastindex)
            while True:  # unit labels right after the name, e.g. "(lbs)" or "(WxHxD)"
                pm = re.match(r"^\(([^)]*)\)\s*:?\s*(.*)$", rest)
                if not pm:
                    break
                label, rest = f"{label} ({pm.group(1)})", pm.group(2)
            val = _value(kind, label, rest)
            if val is None or val == "":
                matched = True  # recognised label with an empty / TBD value
                break
            if slug not in fields:
                fields[slug] = val
            matched = True
            break
        if in_box and not re.match(r"warranty\s*:", line, re.I):
            box.append(line)
            continue
        if not matched:
            unmatched.append(line)
    if box:
        fields["in-the-box"] = "; ".join(box)[:250]
    if unmatched:
        fields["notes"] = " · ".join(unmatched)[:2000]
    return fields, unmatched


def build_tech_spec(r: dict, product_id: str | None) -> dict:
    """Field data for one Tech Specs item (one per model / size)."""
    fields, _ = parse_specs(r.get("specs_text") or "")
    model = r.get("mfr_pn") or r.get("model") or ""
    data = {"name": model, "slug": re.sub(r"[^a-z0-9]+", "-", model.lower()).strip("-"), "model-number": model}
    size = re.search(r"(\d{2,3})", fields.get("screen-size", "")) or re.match(r"(\d{2,3})", model)
    if size:
        data["sort-order"] = int(size.group(1))
        fields.setdefault("screen-size", f'{size.group(1)}"')
    if not fields.get("shipping-weight") and r.get("ship_weight"):
        fields["shipping-weight"] = f"{r['ship_weight']} lbs"
    if product_id:
        data["product"] = product_id
    data.update(fields)
    return data
