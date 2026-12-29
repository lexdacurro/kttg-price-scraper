#!/usr/bin/env python3
"""
Kirk The TV Guy - 21st Century Distributing -> Webflow product sync

Steps
  python kirk_sync.py login            Opens Chrome. You sign in to 21st Century yourself, then press Enter.
                                       Only the browser session is saved (auth/state.json), never your password.
  python kirk_sync.py scrape           Collects Samsung, TCL, Sony and LG TVs into data/products.csv + .json
  python kirk_sync.py push             Shows what would change in Webflow (nothing is written).
  python kirk_sync.py push --apply     Creates/updates the products in Webflow as DRAFTS.

Run `python kirk_sync.py <command> --help` for all options.

Author: Lex Dacs
"""
from __future__ import annotations

__author__ = "Lex Dacs"

import argparse
import csv
import datetime as dt
import json
import os
import random
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote_plus

from techspecs import TECH_SPECS_COLLECTION, build_tech_spec
from photos import Icecat, Uploader, folder_photos, series_guess, sizeless

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RAW = DATA / "raw"
IMAGES = DATA / "images"
PHOTOS = ROOT / "photos"  # your own gallery photos: photos/<Brand>/<Series>/
AUTH = ROOT / "auth" / "state.json"
BASE = os.environ.get("KIRK_BASE", "https://21stcenturydist.com/")  # override only for testing

DEFAULT_BRANDS = ["Samsung", "TCL", "Sony", "LG"]

# Accessory / AV brands to add, in the order Brandon suggested (scrape --accessories).
# Each entry: brand name as shown on the site -> what 21st Century titles start with, an optional
# filter (only keep titles matching it) and the Shop category to use when the item code doesn't decide it.
ACCESSORY_BRANDS = {
    "Sonos":        {"aliases": ["sonos"]},
    "Eero":         {"aliases": ["eero", "amazon eero"], "category": "network"},
    "Sanus":        {"aliases": ["sanus"], "category": "mount"},
    "Mantel Mount": {"aliases": ["mantel mount", "mantelmount"], "category": "mount"},
    "Strong":       {"aliases": ["strong"], "category": "mount"},
    "Episode":      {"aliases": ["episode"]},
    "Denon":        {"aliases": ["denon"]},
    "Marantz":      {"aliases": ["marantz"]},
    "Yamaha":       {"aliases": ["yamaha"]},
    "Sony":         {"aliases": ["sony"], "only": r"projector|projection", "category": "projectors"},  # Sony projectors only
    "Ring":         {"aliases": ["ring"], "category": "security"},
    "Lutron":       {"aliases": ["lutron"], "category": "smarthome"},
    "URC":          {"aliases": ["urc", "universal remote control"], "category": "smarthome"},
}

# ---- Your Webflow store (Kirk The TV Guy) -------------------------------------------------
PRODUCTS_COLLECTION = "6ae166fa7d012c7c308e07a9"
TV_CATALOG_COLLECTION = "6b065f2d286070486fd1406c"  # "Catalog Products" CMS collection (push --target cms)
CATEGORY_TV = "6ae57b3abe6d6c50055b3eb7"
PRODUCT_TYPE_PHYSICAL = "ff42fee0113744f693a764e3431a9cc2"
BRAND_OPTION = {  # "Brands" option field on Products
    "samsung": "fcde8e15df8bd8a23b3ab7eff926e4ee",
    "lg": "ffab6897b888924ed0c370509810fc8d",
    "sony": "61df03b7cd49921d5ddeea75a66b77da",
    "tcl": "c6aaf1e432d9480efb694fd0e21d4c5c",
}
BRAND_ITEM = {  # "Brand" reference (Brands collection)
    "samsung": "6ae58014206de5b296fee016",
    "lg": "6ae58014206de5b296fee014",
    "sony": "6ae58014206de5b296fee018",
    "tcl": "6ae58014206de5b296fee020",
    "sonos": "6b14b9c21ca78963837eb137",
    "eero": "6b14b9c21ca78963837eb139",
    "sanus": "6b14b9c21ca78963837eb13b",
    "mantel mount": "6b14b9c21ca78963837eb13d",
    "strong": "6b14b9c21ca78963837eb13f",
    "episode": "6b14b9c21ca78963837eb141",
    "denon": "6b14b9c21ca78963837eb143",
    "marantz": "6b14b9c21ca78963837eb145",
    "yamaha": "6b14b9c21ca78963837eb147",
    "ring": "6b14b9c21ca78963837eb149",
    "lutron": "6b14b9c21ca78963837eb14b",
    "urc": "6b14b9c21ca78963837eb14d",
}
# 21st Century item-code prefix -> your shop category (Categories collection). Add more as you create categories.
CATEGORY_PROJECTORS = "6ae57a98a5213d1e24687c83"
CATEGORY_BY_PREFIX = {
    "TVS": CATEGORY_TV,
    "SPK": "6ae57b0955767b4cb08abc6a",  # Speakers (incl. soundbars)
    "AUD": "6ae57a9373ddec16216f36b2",  # Audio
    "DVD": "6ae57ae69b0bc99c07c1b586",  # Audio Video (players)
    "ACC": "6ae57ae69b0bc99c07c1b586",  # Audio Video (accessories)
    "STD": "6ae57ad68b346923f3f588ac",  # TV Mount (stands and mounts)
    "LUT": "6ae57a8ed7360495567f3744",  # Smart Home & Control (lighting control)
    "LIT": "6ae57a8ed7360495567f3744",  # Smart Home & Control (lighting)
    "SHA": "6ae57a8ed7360495567f3744",  # Smart Home & Control (shades)
    "REM": "6ae57a8ed7360495567f3744",  # Smart Home & Control (remotes and control)
}


CATEGORY_COMMERCIAL = "6afa7651a3d08fc3ba2486a1"  # Commercial (fills the Commercial Products page)

# 21st Century files signage and business displays under the same TVS code as home TVs,
# so commercial products are recognised from their name, model number and description.
COMMERCIAL_NAME_RX = re.compile(
    r"\b(signage|video ?wall|interactive (?:display|whiteboard)|commercial|hospitality|pro:?centric|business tv|"
    r"professional display|bravia professional|smart signage|kiosk|menu ?board|e-?paper|led wall|direct view led|"
    r"the wall|display special order|series display|uhd display|fhd display|4k display)\b", re.I)
COMMERCIAL_MODEL_RX = re.compile(  # Samsung QM/QH/QB/QE/QP, BE..-H, WM/WA flip, VM/VH video wall, IAB/IAC The Wall; LG UL/UH/UM/TR..; Sony FW-
    r"\b(Q[MHBEP]\d{2,3}[A-Z]\w*|BE\d{2}[A-Z]{1,3}(?:-H)?|WM\d{2}[A-Z]?|WA\d{2}[A-Z]?|VM\d{2}[A-Z]+|VH\d{2}[A-Z]+(?:-E)?|"
    r"IA[BC]\d{3,4}\w*|IE\d{3}[A-Z]?|OM\d{2}[A-Z]?|EM\d{2}[A-Z]?|\d{2}U[LHMRNS]\d{3,4}[A-Z\-]*|\d{2}T[RNC]\d{3}[A-Z\-]*|"
    r"\d{2}XS\d[A-Z]*|FW-?\d{2}[A-Z0-9]+)\b")
COMMERCIAL_TEXT_RX = re.compile(
    r"\b(24/7|16/7|digital signage|signage|business environment|your business|commercial[- ]grade|MagicInfo|webOS Signage|"
    r"Samsung VXT|hotel|hospitality|video wall|Tizen Enterprise|Business TV App|Crestron)\b", re.I)
STRONG_COMMERCIAL_MODEL_RX = re.compile(r"\b(Q[MHBEP]\d{2,3}[A-Z]|BE\d{2}[A-Z]|WM\d{2}[A-Z]|WA\d{2}[A-Z]|VM\d{2}[A-Z]|VH\d{2}[A-Z]|IA[BC]\d{3})")


def is_commercial(r: dict) -> bool:
    """True for signage, video walls, interactive/flip displays, business/hospitality TVs, pro displays."""
    name = r.get("title") or r.get("name") or ""
    model = r.get("mfr_pn") or r.get("model") or ""
    text = " ".join(str(r.get(k) or "") for k in ("overview_html", "features_html", "specs_text"))
    text = re.sub(r"<[^>]+>", " ", text)
    if COMMERCIAL_NAME_RX.search(name):
        return True
    if COMMERCIAL_MODEL_RX.search(model) or COMMERCIAL_MODEL_RX.search(name):
        return bool(STRONG_COMMERCIAL_MODEL_RX.search(f"{model} {name}")) or bool(COMMERCIAL_TEXT_RX.search(f"{name} {text}"))
    return len(COMMERCIAL_TEXT_RX.findall(text)) >= 2


CATEGORY_BY_KEY = {  # used by ACCESSORY_BRANDS "category"
    "network": "6ae57a9d7af50b71ca4f6780",
    "mount": "6ae57ad68b346923f3f588ac",
    "security": "6ae57af6a5213d1e2468834b",  # Home Security
    "smarthome": "6ae57a8ed7360495567f3744",  # Smart Home & Control (Lutron lighting, URC remotes)
    "projectors": CATEGORY_PROJECTORS,
}


def category_for(r: dict) -> str | None:
    """Primary category (the one the Shop filters and the breadcrumb use)."""
    prefix = (r.get("part21") or r.get("code") or "")[:3].upper()
    title = r.get("title") or ""
    if re.search(r"projector|projection", title, re.I) and (prefix == "TVS" or (r.get("brand") or "").lower() == "sony"):
        return CATEGORY_PROJECTORS
    if prefix == "TVS" and is_commercial(r):
        return CATEGORY_COMMERCIAL
    # Single-purpose brands (mounts, Wi-Fi, security) go by brand, so a mount filed under ACC still lands in TV Mount
    key = (ACCESSORY_BRANDS.get(r.get("brand") or "") or {}).get("category")
    if key and key != "projectors":
        return CATEGORY_BY_KEY[key]
    return CATEGORY_BY_PREFIX.get(prefix)


def categories_for(r: dict) -> list[str]:
    """All categories: commercial displays stay in TV as well, so they still show under TVs."""
    main = category_for(r)
    if not main:
        return []
    return [main, CATEGORY_TV] if main == CATEGORY_COMMERCIAL else [main]


# ---- small helpers --------------------------------------------------------------------------
def load_env() -> None:
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return re.sub(r"-{2,}", "-", s)[:250]


def money(s: str) -> float | None:
    m = re.search(r"\$\s?([\d,]+(?:\.\d{1,2})?)", s or "")
    return float(m.group(1).replace(",", "")) if m else None


def log(*a) -> None:
    print(*a, flush=True)


def pause(delay: float) -> None:
    time.sleep(delay + random.uniform(0, delay * 0.5))


# ---- prices ---------------------------------------------------------------------------------
def parse_prices(lines: list[str]) -> dict:
    """Turn the '$' lines from a signed-in product page into cost / MAP / MSRP."""
    out: dict = {"cost": None, "map": None, "msrp": None, "raw": lines}
    for line in lines:
        v = money(line)
        if v is None:
            continue
        low = line.lower()
        if re.search(r"\bmap\b|min(imum)? adv", low):
            out["map"] = out["map"] or v
        elif re.search(r"msrp|retail|list price|suggested", low):
            out["msrp"] = out["msrp"] or v
        elif re.search(r"your price|dealer|cost|net|price|each|ea\b", low) or out["cost"] is None:
            if not re.search(r"save|shipping|freight|over \$|orders? (of|over)", low):
                out["cost"] = out["cost"] or v
    return out


def sell_price(p: dict, markup: float, source: str) -> float | None:
    """msrp: the manufacturer's MSRP as-is. auto/map: MAP first, else dealer cost x markup."""
    if source == "msrp":
        return round(p["msrp"], 2) if p.get("msrp") else None
    if source in ("auto", "map") and p.get("map"):
        return round(p["map"], 2)
    if source == "map":
        return None
    if p.get("cost"):
        price = p["cost"] * markup
        if p.get("msrp"):
            price = min(price, p["msrp"])
        return round(price - 0.01, 2) if price > 50 else round(price, 2)  # e.g. 1299.99
    return None


# ---- text / HTML clean-up -------------------------------------------------------------------
ALLOWED = {"p", "ul", "ol", "li", "b", "strong", "em", "i", "br", "h3", "h4"}


def clean_html(html: str) -> str:
    if not html:
        return ""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    for t in soup.find_all(["script", "style", "img", "iframe"]):
        t.decompose()
    for t in soup.find_all(True):
        if t.name not in ALLOWED:
            t.unwrap()
        else:
            t.attrs = {}
    for t in soup.find_all(["ul", "ol"]):  # lists that hold plain text instead of <li> items
        if not t.find("li"):
            t.name = "p"
    for li in soup.find_all("li"):  # bullets with no surrounding list
        if li.parent is None or li.parent.name not in ("ul", "ol"):
            prev = li.find_previous_sibling()
            if prev is not None and prev.name == "ul" and prev.get("data-wrap"):
                prev.append(li.extract())
            else:
                ul = soup.new_tag("ul", attrs={"data-wrap": "1"})
                li.insert_before(ul)
                ul.append(li.extract())
    for ul in soup.find_all("ul", attrs={"data-wrap": True}):
        del ul["data-wrap"]
    for li in soup.find_all("li"):  # nested <p> inside bullets
        for p in li.find_all("p"):
            p.unwrap()
    for t in soup.find_all(["p", "li", "b", "strong"]):
        if not t.get_text(strip=True):
            t.decompose()
    out = str(soup)
    out = re.sub(r"(<br/?>\s*){3,}", "<br/><br/>", out)
    return re.sub(r"\s{2,}", " ", out).strip()


def specs_html(text: str) -> str:
    from html import escape

    lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
    if not lines:
        return ""
    parts, items = [], []
    for l in lines[1:] if " | " in lines[0] else lines:
        if l.isupper() and len(l) < 60:  # section heading like "PICTURE"
            if items:
                parts.append("<ul>" + "".join(items) + "</ul>")
                items = []
            parts.append(f"<h4>{escape(l.title())}</h4>")
        elif not l.startswith("*"):
            items.append(f"<li>{escape(l)}</li>")
    if items:
        parts.append("<ul>" + "".join(items) + "</ul>")
    return "".join(parts)


def short_overview(rec: dict) -> str:
    paras = [p for p in rec.get("overview_paragraphs") or [] if "SIZES AVAILABLE" not in p.upper()]
    if paras:
        text = max(paras, key=len)
    else:  # first description line under the first feature heading
        lines = [l for l in (rec.get("features_text") or "").split("\n") if len(l) > 40]
        text = lines[0] if lines else ""
    return text[:400].rsplit(" ", 1)[0] + "…" if len(text) > 400 else text


# ---- scraping -------------------------------------------------------------------------------
def js(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def new_browser(p, headed: bool):
    browser = p.chromium.launch(headless=not headed)
    ctx_args = {"viewport": {"width": 1400, "height": 900}}
    if AUTH.exists():
        ctx_args["storage_state"] = str(AUTH)
    ctx = browser.new_context(**ctx_args)
    return browser, ctx


TEST_PAGE = "default.cfm?search=Y&searchterm=TCL&search_descrip=Y"


def is_signed_in(page) -> bool:
    page.goto(BASE + TEST_PAGE, wait_until="domcontentloaded")
    return "Log in to see pricing" not in page.inner_text("body")


def auto_sign_in(ctx, page) -> bool:
    """Sign in with TCD_EMAIL / TCD_PASSWORD from .env, the same way the site's Sign In button does."""
    email, password = env("TCD_EMAIL"), env("TCD_PASSWORD")
    if not email or not password:
        return False
    page.goto(BASE + "default.cfm?page=home", wait_until="domcontentloaded")  # starts a site session
    r = ctx.request.post(BASE + "generalActions.cfm",
                         form={"Action": "SignIn", "email": email, "passwd": password},
                         headers={"X-Requested-With": "XMLHttpRequest", "Referer": BASE + "default.cfm?page=home"})
    try:
        msg = (r.json() or {}).get("ERRORMESSAGE", "")
    except Exception:
        msg = "" if r.ok else f"HTTP {r.status}"
    if msg:
        log(f"21st Century refused the sign-in: {msg}")
        return False
    if not is_signed_in(page):
        log("Sign-in was sent but prices are still hidden. Check TCD_EMAIL / TCD_PASSWORD in .env.")
        return False
    AUTH.parent.mkdir(parents=True, exist_ok=True)
    ctx.storage_state(path=str(AUTH))
    return True


def cmd_login(args) -> None:
    from playwright.sync_api import sync_playwright

    AUTH.parent.mkdir(parents=True, exist_ok=True)
    if env("TCD_EMAIL") and env("TCD_PASSWORD") and not args.manual:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context()
            ok = auto_sign_in(ctx, ctx.new_page())
            browser.close()
        log("Signed in: YES (session saved)" if ok else "Signed in: NO. Try `python kirk_sync.py login --manual`.")
        return
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(viewport={"width": 1300, "height": 900})
        page = ctx.new_page()
        page.goto(BASE + "default.cfm?page=home")
        log("\nA Chrome window is open. Sign in to 21st Century there (Log In button, top of the page).")
        input("When you can see dealer prices, come back here and press Enter... ")
        ctx.storage_state(path=str(AUTH))
        page.goto(BASE + "default.cfm?search=Y&searchterm=TCL&search_descrip=Y")
        signed_in = "Log in to see pricing" not in page.inner_text("body")
        browser.close()
    log(f"Session saved to {AUTH.relative_to(ROOT)}")
    log("Signed in: YES" if signed_in else "Signed in: NO - prices will be missing. Run login again.")


def merge(listing: dict, detail: dict) -> None:
    """Add product-page data to the search-result data without blanking anything out."""
    for k, v in detail.items():
        if v in ("", None, [], {}):
            continue
        if k == "title" and listing.get("title") and listing.get("model") and listing["model"] not in v:
            continue  # the results page had the right name
        listing[k] = v


def is_tv(item: dict) -> bool:
    """21st Century files TVs under item codes starting with TVS. Projectors share that code, so they're left out."""
    code = (item.get("part21") or item.get("code") or "").upper()
    return code.startswith("TVS") and not re.search(r"projector|projection", item.get("title") or "", re.I)


def brand_match(item: dict, brand: str) -> bool:
    title = (item.get("title") or "").lower()
    logo = (item.get("logo") or "").lower()
    aliases = (ACCESSORY_BRANDS.get(brand) or {}).get("aliases") or [brand.lower()]
    for b in aliases:
        flat = b.replace(" ", "")
        if title.startswith(b + " ") or f"/{flat}" in logo or f"{flat}." in logo.rsplit("/", 1)[-1]:
            return True
    return False


# Supplier notes 21st Century puts in product names, which customers shouldn't see
SUPPLIER_NOTE_RX = re.compile(
    r"\s*\((?:XXL PROGRAM MODEL|CONSTRAINED\b[^()]*|SEE MATCHING\b[^()]*|SEE\s+[A-Z0-9-]+[^()]*|ALLOCATED\b[^()]*|"
    r"LIMITED QTY[^()]*|DISCONTINUED[^()]*|CLOSEOUT[^()]*|B[- ]?STOCK[^()]*)\)", re.I)


def clean_name(name: str) -> str:
    """'Samsung *85-inch Video Wall* (XXL PROGRAM MODEL) (CONSTRAINED SEE 98LS03H)' -> 'Samsung 85-inch Video Wall'"""
    n = SUPPLIER_NOTE_RX.sub("", name or "")
    n = n.replace("*", "")
    n = re.sub(r"\s{2,}", " ", n).strip(" -|")
    return n


def cmd_scrape(args) -> None:
    from playwright.sync_api import sync_playwright

    RAW.mkdir(parents=True, exist_ok=True)
    list_js, detail_js = js("extract_list.js"), js("extract_detail.js")
    delay = float(env("DELAY", "1.5"))
    if args.accessories:
        brands = args.brands or list(ACCESSORY_BRANDS)
        args.all_products = True   # these are speakers, mounts, receivers... not TVs
        args.keep_existing = True  # add to the TVs already collected instead of replacing them
    else:
        brands = args.brands or DEFAULT_BRANDS
    found: dict[str, dict] = {}
    warned = False

    with sync_playwright() as p:
        browser, ctx = new_browser(p, args.headed)
        page = ctx.new_page()

        signed_in = is_signed_in(page)
        if not signed_in and env("TCD_EMAIL"):
            log("Signing in to 21st Century...")
            signed_in = auto_sign_in(ctx, page)
        log("Signed in: YES" if signed_in else
            "Signed in: NO - prices will be missing. Add TCD_EMAIL/TCD_PASSWORD to .env or run `python kirk_sync.py login`.")
        warned = True  # already reported above

        for brand in brands:
            log(f"\n== {brand}: searching")
            pg, max_page = 1, 1
            while pg <= max_page:
                url = f"{BASE}default.cfm?search=Y&searchterm={quote_plus(brand)}&search_descrip=Y&p={pg}"
                page.goto(url, wait_until="domcontentloaded")
                res = page.evaluate(list_js)
                max_page = max(max_page, res.get("maxPage") or 1)
                only = (ACCESSORY_BRANDS.get(brand) or {}).get("only") if args.accessories else None
                keep = [i for i in res["items"] if brand_match(i, brand) and (args.all_products or is_tv(i))
                        and (not only or re.search(only, i.get("title") or "", re.I))]
                for it in keep:
                    it["brand"] = brand
                    found.setdefault(it["code"], it)
                log(f"   page {pg}/{max_page}: {len(res['items'])} results, {len(keep)} are {brand} {'products' if args.all_products else 'TVs'}")
                if args.limit and sum(1 for v in found.values() if v["brand"] == brand) >= args.limit:
                    break
                pg += 1
                pause(delay)

        codes = list(found)
        if args.limit:
            per = {}
            codes = [c for c in codes if per.setdefault(found[c]["brand"], []).append(c) or len(per[found[c]["brand"]]) <= args.limit]
        log(f"\n== Reading {len(codes)} product pages")
        for n, code in enumerate(codes, 1):
            cache = RAW / f"{code}.json"
            if cache.exists() and not args.refresh:
                rec = json.loads(cache.read_text(encoding="utf-8"))
                if rec.get("logged_in") or not signed_in:  # re-read only to add missing prices
                    merge(found[code], rec)
                    continue
            try:
                page.goto(f"{BASE}default.cfm?itemsearch={code}&page=products&searchcode=N", wait_until="domcontentloaded")
                rec = page.evaluate(detail_js)
            except Exception as e:  # keep going on a bad page
                log(f"   [{n}/{len(codes)}] {code}: FAILED ({e})")
                continue
            rec["scraped_at"] = dt.datetime.now().isoformat(timespec="seconds")
            cache.write_text(json.dumps(rec, indent=1), encoding="utf-8")
            merge(found[code], rec)
            if not rec.get("logged_in") and not warned:
                log("   ! Not signed in: prices will be empty. Run `python kirk_sync.py login` and scrape again.")
                warned = True
            log(f"   [{n}/{len(codes)}] {code}  {rec.get('title', '')[:70]}")
            pause(delay)

        if args.images:
            IMAGES.mkdir(parents=True, exist_ok=True)
            for code in codes:
                url = found[code].get("image") or found[code].get("thumbnail")
                if not url:
                    continue
                dest = IMAGES / f"{code}{Path(url).suffix or '.png'}"
                if dest.exists():
                    continue
                r = ctx.request.get(url)
                if r.ok:
                    dest.write_bytes(r.body())
            log(f"Images saved to {IMAGES.relative_to(ROOT)}")
        browser.close()

    rows = [found[c] for c in codes if found[c].get("part21") or found[c].get("title")]
    if getattr(args, "keep_existing", False) and (DATA / "products.json").exists():
        # Keep everything collected before (e.g. the TVs) and add or refresh this run's products
        new_codes = {(r.get("part21") or r.get("code") or "").upper() for r in rows}
        old = json.loads((DATA / "products.json").read_text(encoding="utf-8"))
        kept = [r for r in old if (r.get("part21") or r.get("code") or "").upper() not in new_codes]
        log(f"Keeping {len(kept)} products from earlier scrapes and adding {len(rows)} from this run.")
        rows = kept + rows
    write_outputs(rows)


def wants_tech_spec(r: dict) -> bool:
    """Only TVs and displays get a Tech Specs entry (not mounts, cables, etc.)."""
    prefix = (r.get("part21") or r.get("code") or "")[:3].upper()
    return CATEGORY_BY_PREFIX.get(prefix) == CATEGORY_TV or bool(re.search(r"\b(tv|display|monitor|signage)\b", r.get("title") or "", re.I))


def tech_spec_columns(r: dict) -> dict:
    if not wants_tech_spec(r) or not r.get("specs_text"):
        return {"tech_specs": "", "tech_specs_notes": ""}
    ts = build_tech_spec(r, None)
    notes = ts.pop("notes", "")
    for k in ("name", "slug", "model-number"):
        ts.pop(k, None)
    return {"tech_specs": "; ".join(f"{k}={v}" for k, v in ts.items()), "tech_specs_notes": notes}


def stock_total(stock: dict) -> int | None:
    nums = [int(re.sub(r"\D", "", v)) for v in (stock or {}).values() if re.search(r"\d", v or "")]
    return sum(nums) if nums else None


def write_outputs(rows: list[dict]) -> None:
    markup = float(env("MARKUP", "1.30"))
    source = env("PRICE_SOURCE", "msrp")
    for r in rows:
        pr = parse_prices(r.get("price_lines") or [])
        r["dealer_cost"], r["map_price"], r["msrp"] = pr["cost"], pr["map"], pr["msrp"]
        r["sell_price"] = sell_price(pr, markup, source)
    (DATA / "products.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    cols = ["brand", "part21", "mfr_pn", "title", "status", "stock_total", "stock_by_location",
            "dealer_cost", "map_price", "msrp", "sell_price", "ship_weight", "dimensions",
            "image", "url", "overview", "highlights", "tech_specs", "tech_specs_notes",
            "specs_text", "features_text", "scraped_at"]
    with open(DATA / "products.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({**r,
                        "part21": r.get("part21") or r.get("code"),
                        "mfr_pn": r.get("mfr_pn") or r.get("model"),
                        "stock_total": stock_total(r.get("stock")),
                        "stock_by_location": "; ".join(f"{k}: {v}" for k, v in (r.get("stock") or {}).items()),
                        "overview": short_overview(r),
                        "highlights": " | ".join(highlights(r)),
                        **tech_spec_columns(r)})
    priced = sum(1 for r in rows if r.get("sell_price"))
    log(f"\nSaved {len(rows)} products to data/products.csv and data/products.json ({priced} with a price).")
    log("The CSV includes your dealer cost. Keep it private: it is never sent to Webflow.")


# ---- Webflow --------------------------------------------------------------------------------
def highlights(r: dict) -> list[str]:
    items = (r.get("overview_bullets") or []) or (r.get("feature_bullets") or [])
    return [re.sub(r"\s+", " ", i)[:180] for i in items[:4]]


def build_payload(r: dict) -> tuple[dict, dict, dict]:
    """Returns (product core fields, product custom fields, sku fields)."""
    brand = r["brand"]
    b = brand.lower()
    title = clean_name(r.get("title") or "")
    left, _, right = title.partition(" | ")
    pn = r.get("mfr_pn") or r.get("model") or left.replace(brand, "").strip()
    name = f"{brand} {right.strip()}" if right else title
    if pn and pn.lower() not in name.lower():
        name = f"{name} ({pn})"
    slug = slugify(f"{brand}-{pn}")
    cat = category_for(r)

    core = {
        "name": name[:256],
        "slug": slug,
        "description": f"Model {pn}",
        "shippable": True,
        "tax-category": "standard-taxable",
        "ec-product-type": PRODUCT_TYPE_PHYSICAL,
    }
    if cat:
        core["category"] = categories_for(r)

    full = clean_html(r.get("overview_html") or "")
    feats = clean_html(r.get("features_html") or "")
    specs = specs_html(r.get("specs_text") or "")
    rich = full + (f"<h3>Features</h3>{feats}" if feats else "") + (f"<h3>Specifications</h3>{specs}" if specs else "")
    warranty = re.search(r"WARRANTY:?\s*([^\n]+)", r.get("specs_text") or "", re.I)
    custom = {
        "overview": short_overview(r),
        "full-overview": rich[:60000],
        "brands": BRAND_OPTION.get(b),
        "brand": BRAND_ITEM.get(b),
        "warranty-note": warranty.group(1).strip()[:250] if warranty else None,
    }
    if cat:
        custom["primary-category"] = cat
    for i, h in enumerate(highlights(r), 1):
        custom[f"highlight-{i}"] = h
    custom = {k: v for k, v in custom.items() if v}

    sku = {"name": name[:256], "slug": slug, "sku": r.get("part21") or r.get("code")}
    if r.get("image") or r.get("thumbnail"):
        sku["main-image"] = r.get("image") or r.get("thumbnail")
    if r.get("sell_price"):
        sku["price"] = {"value": int(round(r["sell_price"] * 100)), "unit": "USD", "currency": "USD"}
    if env("PRICE_SOURCE", "msrp") != "msrp" and r.get("msrp") and r.get("sell_price") and r["msrp"] > r["sell_price"]:
        sku["compare-at-price"] = {"value": int(round(r["msrp"] * 100)), "unit": "USD", "currency": "USD"}
    return core, custom, sku


class Webflow:
    def __init__(self, token: str, site: str):
        import requests

        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}", "accept": "application/json",
                               "content-type": "application/json"})
        self.site = site

    def call(self, method: str, path: str, body: dict | None = None) -> dict:
        url = os.environ.get("WEBFLOW_API_BASE", "https://api.webflow.com/v2") + path  # override only for testing
        for attempt in range(5):
            r = self.s.request(method, url, json=body, timeout=60)
            if r.status_code == 429:
                wait = int(r.headers.get("Retry-After", "10"))
                log(f"   Webflow rate limit, waiting {wait}s")
                time.sleep(wait)
                continue
            if r.status_code >= 400:
                raise RuntimeError(f"{method} {path} -> {r.status_code}: {r.text[:500]}")
            time.sleep(1.05)  # stay under 60 requests/minute
            return r.json() if r.text else {}
        raise RuntimeError(f"{method} {path}: rate limited too many times")

    def items(self, collection: str) -> list[dict]:
        out, off = [], 0
        while True:
            res = self.call("GET", f"/collections/{collection}/items?limit=100&offset={off}")
            items = res.get("items") or []
            out += items
            off += len(items)
            if not items or off >= (res.get("pagination") or {}).get("total", 0):
                return out

    def products(self) -> list[dict]:
        out, off = [], 0
        while True:
            res = self.call("GET", f"/sites/{self.site}/products?limit=100&offset={off}")
            items = res.get("items") or []
            out += items
            off += len(items)
            if not items or off >= (res.get("pagination") or {}).get("total", 0):
                return out


def link_tech_spec(wf: "Webflow", spec: dict, spec_match: dict | None, pid: str, product_match: dict | None,
                   collection: str = PRODUCTS_COLLECTION, linked: list | None = None) -> None:
    """Create or update this model's Tech Specs entry and add it to the item's Features (spec table)."""
    data = {k: v for k, v in {**spec, "product": pid if collection == PRODUCTS_COLLECTION else None}.items() if v not in (None, "", False)}
    try:
        if spec_match:
            sid = spec_match["id"]
            data.pop("slug", None)
            wf.call("PATCH", f"/collections/{TECH_SPECS_COLLECTION}/items/{sid}", {"fieldData": data})
        else:
            res = wf.call("POST", f"/collections/{TECH_SPECS_COLLECTION}/items",
                          {"isArchived": False, "isDraft": False, "fieldData": data})
            sid = res.get("id") or ((res.get("items") or [{}])[0].get("id"))
        if linked is None:
            linked = list(((product_match or {}).get("product") or {}).get("fieldData", {}).get("features") or [])
        if sid and sid not in linked:
            wf.call("PATCH", f"/collections/{collection}/items/{pid}", {"fieldData": {"features": linked + [sid]}})
            linked.append(sid)  # so several sizes can be linked one after another
    except RuntimeError as e:
        log(f"     ! Tech Specs not saved: {e}")


def pick_photos(r, match, sku, args, icecat, max_extra, needed):
    """Choose this TV's extra photos. Returns (note for the log, list of files/URLs or None)."""
    brand, pn = r["brand"], r.get("mfr_pn") or r.get("model") or ""
    have = ((match or {}).get("skus") or [{}])[0].get("fieldData", {}).get("more-images") or []
    if have and not args.refresh_photos:
        return f"keeps its {len(have)} gallery photos (use --refresh-photos to replace)", None
    files, folder = folder_photos(PHOTOS, brand, pn)
    if files:
        return f"{len(files[:max_extra])} from photos/{brand}/{folder}/", files[:max_extra]
    urls = icecat.gallery(brand, pn)[:max_extra] if icecat and pn else []
    if urls:
        return f"{len(urls)} from Icecat", urls
    needed.append({"brand": brand, "model": pn, "series_guess": series_guess(pn),
                   "suggested_folder": f"photos/{brand}/{series_guess(pn)}/"})
    return "none found (see data/photos_needed.csv)", None


def select_rows(args) -> list[dict]:
    rows = json.loads((DATA / "products.json").read_text(encoding="utf-8"))
    if not (args.all_products or (getattr(args, "target", "store") == "cms" and not args.tvs_only)):
        skipped = [r for r in rows if not is_tv(r)]
        rows = [r for r in rows if is_tv(r)]
        if skipped:
            log(f"Leaving out {len(skipped)} non-TV products (use --all-products to include them).")
    if args.only_prefix:
        rows = [r for r in rows if (r.get("part21") or r.get("code") or "").upper().startswith(tuple(p.upper() for p in args.only_prefix))]
    if args.brands:
        rows = [r for r in rows if r["brand"].lower() in {b.lower() for b in args.brands}]
    if args.limit:
        rows = rows[: args.limit]
    return rows


def cmd_push(args) -> None:
    if args.target == "cms":
        return cmd_push_cms(args)
    rows = select_rows(args)

    token, site = env("WEBFLOW_TOKEN"), env("WEBFLOW_SITE_ID", "6ad3e12093de629792cd4c93")
    if not token:
        sys.exit("WEBFLOW_TOKEN is missing in .env (see README).")
    wf = Webflow(token, site)
    log("Reading your current Webflow products...")
    existing = {}
    for it in wf.products():
        prod, skus = it.get("product") or {}, it.get("skus") or []
        keys = [prod.get("fieldData", {}).get("slug")] + [s.get("fieldData", {}).get("sku") for s in skus]
        for k in filter(None, keys):
            existing[k.lower()] = it

    specs_by_model = {}
    if not args.no_specs:
        for it in wf.items(TECH_SPECS_COLLECTION):
            fd = it.get("fieldData") or {}
            for k in filter(None, [fd.get("model-number"), fd.get("slug"), fd.get("name")]):
                specs_by_model[k.lower()] = it

    show_prices = (args.prices or env("SHOW_PRICES", "on")).lower() not in ("off", "no", "false", "0")
    source, markup = env("PRICE_SOURCE", "msrp").lower(), float(env("MARKUP", "1.30"))
    for r in rows:  # use the current price settings, even if the scrape ran with different ones
        r["sell_price"] = sell_price({"cost": r.get("dealer_cost"), "map": r.get("map_price"), "msrp": r.get("msrp")}, markup, source)
    photos_on = not args.no_photos and env("PHOTOS", "on").lower() not in ("off", "no", "false", "0")
    icecat = None
    if photos_on and not args.no_icecat and env("ICECAT", "on").lower() not in ("off", "no", "false", "0"):
        icecat = Icecat(env("ICECAT_USER"), DATA / "icecat_cache.json")
    uploader = Uploader(wf, DATA / "uploaded_photos.json")
    max_extra = max(0, int(env("MAX_PHOTOS", "6")) - 1)  # photo 1 is the 21st Century picture
    needed = []
    report, mode = [], "APPLY" if args.apply else "DRY RUN (nothing is written; add --apply)"
    log(f"\n{mode}: {len(rows)} products  |  prices {'ON' if show_prices else 'OFF ($0, shown as call for pricing)'}\n")
    for r in rows:
        core, custom, sku = build_payload(r)
        match = existing.get((sku.get("sku") or "").lower()) or existing.get(core["slug"])
        action = "update" if match else "create"
        old_price = (((match or {}).get("skus") or [{}])[0].get("fieldData", {}).get("price") or {}).get("value")
        if not show_prices:
            # Pricing switched off: every product goes in at $0 (Webflow needs a price), including ones already priced
            sku["price"] = {"value": 0, "unit": "USD", "currency": "USD"}
            sku.pop("compare-at-price", None)
            send_price = True
        else:
            if "price" not in sku and source == "msrp":
                # No MSRP listed: add it anyway at $0 so the shop shows "Contact us for pricing"
                sku["price"] = {"value": 0, "unit": "USD", "currency": "USD"}
            if action == "create" and "price" not in sku:
                log(f"  SKIP   {core['name'][:70]}  (no price: sign in and scrape again, check MARKUP, or use --prices off)")
                report.append({"action": "skip-no-price", "name": core["name"], "slug": core["slug"]})
                continue
            # Existing products keep their price unless asked, or unless it is $0 from when pricing was off
            send_price = action == "create" or args.update_prices or (not old_price and sku["price"]["value"] > 0)
            if send_price and source == "msrp" and action == "update":
                sku["compare-at-price"] = None  # MSRP mode: clear any old crossed-out "was" price
        if not send_price:
            sku.pop("price", None)
            sku.pop("compare-at-price", None)
        photo_note, gallery = "", None
        if photos_on:
            photo_note, gallery = pick_photos(r, match, sku, args, icecat, max_extra, needed)
        shown = "no change" if "price" not in sku else ("hidden" if not show_prices else f"${sku['price']['value'] / 100:,.2f}")
        log(f"  {action.upper():6} {core['name'][:70]}  {shown}")
        if photo_note:
            log(f"         Photos: {photo_note}")
        spec = None
        if not args.no_specs and wants_tech_spec(r) and r.get("specs_text"):
            spec = build_tech_spec(r, None)
            spec_match = specs_by_model.get(spec["model-number"].lower()) or specs_by_model.get(spec["slug"])
            n = len([k for k in spec if k not in ("name", "slug", "model-number", "notes", "sort-order")])
            log(f"         Tech Specs: {'update' if spec_match else 'create'} {spec['model-number']} ({n} fields matched)")
        report.append({"action": action, "name": core["name"], "slug": core["slug"], "price": shown, "photos": photo_note,
                       "tech_specs": ("update" if spec and spec_match else "create") if spec else ""})
        if not args.apply:
            continue
        try:
            if gallery:
                urls = [uploader.url(g) if isinstance(g, Path) else g for g in gallery]
                if "main-image" not in sku and not ((match or {}).get("skus") or [{}])[0].get("fieldData", {}).get("main-image"):
                    sku["main-image"], urls = urls[0], urls[1:]
                if urls:
                    sku["more-images"] = [{"url": u} for u in urls]
            if action == "create":
                try:
                    res = wf.call("POST", f"/sites/{site}/products",
                                  {"publishStatus": "staging", "product": {"fieldData": {**core, **custom}}, "sku": {"fieldData": sku}})
                    pid = (res.get("product") or {}).get("id")
                except RuntimeError as e:
                    if " 400:" not in str(e):
                        raise
                    if "more-images" in sku:
                        sku["more-images"] = [i["url"] for i in sku["more-images"]]
                    # Store API refused the extra fields: create the basics, then add the rest via the CMS
                    res = wf.call("POST", f"/sites/{site}/products",
                                  {"publishStatus": "staging", "product": {"fieldData": core}, "sku": {"fieldData": sku}})
                    pid = (res.get("product") or {}).get("id")
                    if pid and custom:
                        wf.call("PATCH", f"/collections/{PRODUCTS_COLLECTION}/items/{pid}", {"fieldData": custom})
            else:
                pid = match["product"]["id"]
                sid = match["skus"][0]["id"]
                if args.keep_names:
                    core.pop("name", None)
                    sku.pop("name", None)
                core.pop("slug", None)
                sku.pop("slug", None)
                try:
                    wf.call("PATCH", f"/sites/{site}/products/{pid}", {"publishStatus": "staging", "product": {"fieldData": {**core, **custom}}})
                except RuntimeError as e:
                    if " 400:" not in str(e):
                        raise
                    wf.call("PATCH", f"/sites/{site}/products/{pid}", {"publishStatus": "staging", "product": {"fieldData": core}})
                    if custom:
                        wf.call("PATCH", f"/collections/{PRODUCTS_COLLECTION}/items/{pid}", {"fieldData": custom})
                try:
                    wf.call("PATCH", f"/sites/{site}/products/{pid}/skus/{sid}", {"sku": {"fieldData": sku}})
                except RuntimeError as e:
                    if " 400:" not in str(e) or not ("compare-at-price" in sku or "more-images" in sku):
                        raise
                    # Webflow refused an empty compare-at price: set it to $0 instead (the site hides $0)
                    if "compare-at-price" in sku:
                        sku["compare-at-price"] = {"value": 0, "unit": "USD", "currency": "USD"}
                    if "more-images" in sku:  # try the other accepted format for the gallery
                        sku["more-images"] = [i["url"] if isinstance(i, dict) else i for i in sku["more-images"]]
                    wf.call("PATCH", f"/sites/{site}/products/{pid}/skus/{sid}", {"sku": {"fieldData": sku}})
            if spec and pid:
                link_tech_spec(wf, spec, spec_match, pid, match)
            if action == "create" and pid and not args.live:
                try:  # keep new products hidden until you review them
                    wf.call("PATCH", f"/collections/{PRODUCTS_COLLECTION}/items/{pid}", {"isDraft": True, "fieldData": {}})
                except RuntimeError as e:
                    log(f"     ! could not mark as draft ({e}). It will go live on your next publish.")
        except RuntimeError as e:
            log(f"     ! failed: {e}")
            report[-1]["action"] = f"error: {e}"[:300]

    with open(DATA / "push_report.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["action", "name", "slug", "price", "photos", "tech_specs"])
        w.writeheader()
        w.writerows(report)
    if icecat:
        icecat.save()
    if photos_on:
        with open(DATA / "photos_needed.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["brand", "model", "series_guess", "suggested_folder"])
            w.writeheader()
            w.writerows(needed)
        if needed:
            series = sorted({(n["brand"], n["series_guess"]) for n in needed})
            log(f"\n{len(needed)} TVs have no extra photos yet ({len(series)} series). "
                "List saved to data/photos_needed.csv. Add a folder for each series, e.g.:")
            for b, sr in series[:8]:
                log(f"   photos/{b}/{sr}/")
    log(f"\nDone. Summary saved to data/push_report.csv")


def screen_size(r: dict) -> int | None:
    m = re.search(r'(\d{2,3})\s*(?:"|”|-?\s*inch|\s*in\b|-in\b|” class)', r.get("title") or "", re.I)
    if not m:
        m = re.match(r"[A-Z]*-?(\d{2,3})", r.get("mfr_pn") or r.get("model") or "")
    n = int(m.group(1)) if m else None
    return n if n and 19 <= n <= 120 else None


def series_name(name: str, brand: str) -> str:
    """'LG 97 Inch LG OLED evo AI G6 4K Smart TV 2026 (OLED97G6WUA)' -> 'LG OLED evo AI G6 4K Smart TV 2026'"""
    n = re.sub(r"\s*\([^()]*\)\s*$", "", name)                                        # model in brackets at the end
    n = re.sub(r"(?i)\*?\b\d{2,3}(?:\.\d)?\s*(?:-\s*)?(?:inch(?:es)?|in\b\.?|\"|”|''|class)\s*", "", n)  # 97 Inch, 65-inch, 85"
    n = re.sub(r"\s{2,}", " ", n).strip(" -|")
    b = re.escape(brand)
    n = re.sub(rf"(?i)^({b})\s+\1\b", r"\1", n)                                       # 'LG LG OLED' -> 'LG OLED'
    if not re.match(rf"(?i)^{b}\b", n):
        n = f"{brand} {n}"
    return n


def catalog_units(rows: list[dict]) -> list[list[dict]]:
    """Put every size of the same TV series together (one catalog product with size options).
    Other products, and TVs without a readable size, stay one per item."""
    groups, order = {}, []
    for r in rows:
        pn = r.get("mfr_pn") or r.get("model") or ""
        key = None
        if is_tv(r) and screen_size(r) and pn:
            key = (r["brand"].lower(), sizeless(pn))
        k = key or ("single", id(r))
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(r)
    units = []
    for k in order:
        members = groups[k]
        # Same model listed twice (e.g. two 21st Century codes): keep the first
        seen, uniq = set(), []
        for m in members:
            pn = (m.get("mfr_pn") or m.get("model") or "").upper()
            if pn in seen:
                continue
            seen.add(pn)
            uniq.append(m)
        units.append(sorted(uniq, key=lambda m: screen_size(m) or 0) if k[0] != "single" else uniq)
    return units


def cmd_push_cms(args) -> None:
    """Push products to the "Catalog Products" CMS collection (no store-item limit). Every size of a TV series
    becomes ONE product with size options (like the store's Select Screen Size), with a Tech Specs entry per size."""
    rows = select_rows(args)
    token, site = env("WEBFLOW_TOKEN"), env("WEBFLOW_SITE_ID", "6ad3e12093de629792cd4c93")
    if not token:
        sys.exit("WEBFLOW_TOKEN is missing in .env (see README).")
    wf = Webflow(token, site)
    log("Reading your store products and Catalog Products...")
    in_store = set()
    for it in wf.products():
        prod, skus = it.get("product") or {}, it.get("skus") or []
        for k in filter(None, [prod.get("fieldData", {}).get("slug")] + [x.get("fieldData", {}).get("sku") for x in skus]):
            in_store.add(k.lower())
    catalog_items = list(wf.items(TV_CATALOG_COLLECTION))
    by_slug = {(it.get("fieldData") or {}).get("slug", "").lower(): it for it in catalog_items}
    by_sku = {}
    for it in catalog_items:
        fd = it.get("fieldData") or {}
        for code in filter(None, [fd.get("sku")] + [x.split("|")[2] for x in (fd.get("sizes") or "").split(";") if x.count("|") >= 3]):
            by_sku.setdefault(code.lower(), []).append(it)
    specs_by_model = {}
    if not args.no_specs:
        for it in wf.items(TECH_SPECS_COLLECTION):
            fd = it.get("fieldData") or {}
            for k in filter(None, [fd.get("model-number"), fd.get("slug"), fd.get("name")]):
                specs_by_model[k.lower()] = it

    show_prices = (args.prices or env("SHOW_PRICES", "on")).lower() not in ("off", "no", "false", "0")
    source, markup = env("PRICE_SOURCE", "msrp").lower(), float(env("MARKUP", "1.30"))
    photos_on = not args.no_photos and env("PHOTOS", "on").lower() not in ("off", "no", "false", "0")
    icecat = Icecat(env("ICECAT_USER"), DATA / "icecat_cache.json") if photos_on and not args.no_icecat and env("ICECAT", "on").lower() not in ("off", "no", "false", "0") else None
    uploader = Uploader(wf, DATA / "uploaded_photos.json")
    max_extra = max(0, int(env("MAX_PHOTOS", "6")) - 1)
    needed, report, to_archive = [], [], {}

    units = catalog_units(rows)
    multi = sum(1 for u in units if len(u) > 1)
    mode = "APPLY" if args.apply else "DRY RUN (nothing is written; add --apply)"
    log(f"\n{mode}: {len(rows)} scraped items -> {len(units)} catalog products ({multi} with several sizes)"
        f"  |  prices {'ON' if show_prices else 'OFF (shown as Contact us for pricing)'}\n")

    for members in units:
        for r in members:
            r["sell_price"] = sell_price({"cost": r.get("dealer_cost"), "map": r.get("map_price"), "msrp": r.get("msrp")}, markup, source)
        main = members[-1]  # the largest size describes the series
        core, custom, sku = build_payload(main)
        grouped = is_tv(main) and screen_size(main) is not None
        codes = []
        for r in members:
            _, _, s_ = build_payload(r)
            codes.append((s_.get("sku") or "").lower())
        if args.skip_store and any(c in in_store for c in codes):
            log(f"  STORE  {core['name'][:70]}  (already a store product, left alone)")
            report.append({"action": "in-store", "name": core["name"], "slug": core["slug"]})
            continue

        brand = main["brand"]
        if grouped:
            name = series_name(core["name"], brand)
            slug = slugify(f"{brand}-{sizeless(main.get('mfr_pn') or main.get('model') or '')}")
        else:
            name, slug = core["name"], core["slug"]
        # Find the existing catalog product: same slug, or (first run after this update) the old item of one of these sizes
        match = by_slug.get(slug)
        if not match:
            for c in codes:
                for it in by_sku.get(c, []):
                    if not it.get("isArchived"):
                        match = it
                        break
                if match:
                    break
        action = "update" if match else "create"
        old = (match or {}).get("fieldData") or {}

        prices = [r["sell_price"] for r in members if show_prices and r.get("sell_price")]
        price = f"{min(prices):.2f}" if prices else "0"
        sizes = []
        for r, code in zip(members, codes):
            pn = r.get("mfr_pn") or r.get("model") or ""
            rp = f"{r['sell_price']:.2f}" if show_prices and r.get("sell_price") else "0"
            sizes.append(f"{screen_size(r) or ''}|{pn}|{code.upper()}|{rp}")
        size_list = [f'{screen_size(r)}"' for r in members if screen_size(r)]
        send_price = action == "create" or not show_prices or args.update_prices or (KC_NUM(old.get("price")) == 0 and price != "0")
        fd = {
            "name": name, "slug": slug,
            "description": (f"Available in {', '.join(size_list)}" if len(members) > 1 else core["description"]),
            "model-number": ", ".join(r.get("mfr_pn") or r.get("model") or "" for r in members),
            "sku": codes[0].upper(), "sizes": ";".join(sizes) if grouped else "",
            "screen-size": screen_size(main) if grouped else None, "main-image": sku.get("main-image"),
            "brand": custom.get("brand"), "categories": categories_for(main) or None,
            "primary-category": category_for(main),
            **{k: custom.get(k) for k in ("overview", "full-overview", "highlight-1", "highlight-2", "highlight-3", "highlight-4", "warranty-note")},
        }
        if send_price:
            fd["price"] = price
            cap = (sku.get("compare-at-price") or {}).get("value") if show_prices and len(members) == 1 else None
            fd["compare-at-price"] = f"{cap / 100:.2f}" if cap else ""
        if main.get("ship_weight") and len(members) == 1:
            fd["shipping-weight"] = f"{main['ship_weight']} lbs"
        if action == "update":
            if (old.get("slug") or "") != slug and by_slug.get(slug) is None:
                pass  # old per-size item becomes the series product: it gets the series slug
            else:
                fd.pop("slug", None)
            if args.keep_names:
                fd.pop("name", None)
        fd = {k: v for k, v in fd.items() if v not in (None, "")}

        # Old one-per-size items for these sizes (other than the one we keep) get archived
        keep_id = (match or {}).get("id")
        for c in codes:
            for it in by_sku.get(c, []):
                if it.get("id") != keep_id and not it.get("isArchived"):
                    to_archive[it["id"]] = (it.get("fieldData") or {}).get("name", "")

        photo_note, gallery = "", None
        if photos_on:
            fake = {"skus": [{"fieldData": {"more-images": old.get("more-images")}}]} if match else None
            photo_note, gallery = pick_photos(main, fake, sku, args, icecat, max_extra, needed)
        shown = "no change" if not send_price else ("hidden" if price == "0" else (f"from ${float(price):,.2f}" if len(members) > 1 else f"${float(price):,.2f}"))
        log(f"  {action.upper():6} {name[:70]}  {shown}")
        if len(members) > 1:
            log(f"         Sizes: {', '.join(size_list)}")
        if photo_note:
            log(f"         Photos: {photo_note}")
        specs = []
        if not args.no_specs:
            for r in members:
                if wants_tech_spec(r) and r.get("specs_text"):
                    sp = build_tech_spec(r, None)
                    specs.append((sp, specs_by_model.get(sp["model-number"].lower()) or specs_by_model.get(sp["slug"])))
        report.append({"action": action, "name": name, "slug": slug, "price": shown, "photos": photo_note,
                       "sizes": ", ".join(size_list), "tech_specs": len(specs) or ""})
        if not args.apply:
            continue
        try:
            if gallery:
                urls = [uploader.url(g) if isinstance(g, Path) else g for g in gallery]
                if "main-image" not in fd and not old.get("main-image"):
                    fd["main-image"], urls = urls[0], urls[1:]
                if urls:
                    fd["more-images"] = [{"url": u} for u in urls]
            if action == "create":
                body = {"isArchived": False, "isDraft": not args.live, "fieldData": fd}
                try:
                    res = wf.call("POST", f"/collections/{TV_CATALOG_COLLECTION}/items", body)
                except RuntimeError as e:
                    if " 400:" not in str(e) or "more-images" not in fd:
                        raise
                    fd["more-images"] = [i["url"] for i in fd["more-images"]]  # the other accepted format
                    res = wf.call("POST", f"/collections/{TV_CATALOG_COLLECTION}/items", body)
                iid = res.get("id") or ((res.get("items") or [{}])[0].get("id"))
                saved = res.get("fieldData") or ((res.get("items") or [{}])[0].get("fieldData")) or {}
            else:
                iid = match["id"]
                res = wf.call("PATCH", f"/collections/{TV_CATALOG_COLLECTION}/items/{iid}", {"fieldData": fd})
                saved = res.get("fieldData") or {}
            if "more-images" in fd and iid:
                # The page shows the gallery from these links (Webflow's own copies of the photos)
                links = " ".join(i.get("url") for i in (saved.get("more-images") or []) if isinstance(i, dict) and i.get("url"))
                links = links or " ".join(i["url"] for i in fd["more-images"])
                wf.call("PATCH", f"/collections/{TV_CATALOG_COLLECTION}/items/{iid}", {"fieldData": {"gallery-urls": links}})
            if specs and iid:
                linked = [] if len(members) > 1 else list(old.get("features") or [])
                if len(members) > 1:
                    wf.call("PATCH", f"/collections/{TV_CATALOG_COLLECTION}/items/{iid}", {"fieldData": {"features": []}})
                for sp, sm in specs:
                    link_tech_spec(wf, sp, sm, iid, None, collection=TV_CATALOG_COLLECTION, linked=linked)
            by_slug[slug] = {"id": iid, "fieldData": {**old, **fd}}
        except RuntimeError as e:
            log(f"     ! failed: {e}")
            report[-1]["action"] = f"error: {e}"[:300]

    if to_archive:
        log(f"\n{len(to_archive)} old one-size catalog items are now part of a series product"
            + (" and were archived (Webflow CMS > Catalog Products > Archived; nothing is deleted)." if args.apply else " and will be archived with --apply."))
        if args.apply:
            for iid, nm in to_archive.items():
                try:
                    wf.call("PATCH", f"/collections/{TV_CATALOG_COLLECTION}/items/{iid}", {"isArchived": True, "fieldData": {}})
                except RuntimeError as e:
                    log(f"     ! could not archive {nm[:60]}: {e}")

    with open(DATA / "push_report.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["action", "name", "slug", "price", "sizes", "photos", "tech_specs"])
        w.writeheader()
        w.writerows(report)
    if icecat:
        icecat.save()
    if photos_on:
        with open(DATA / "photos_needed.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["brand", "model", "series_guess", "suggested_folder"])
            w.writeheader()
            w.writerows(needed)
    created = sum(1 for x in report if x["action"] == "create")
    log(f"\nDone. Summary saved to data/push_report.csv")
    if args.apply and created and not args.live:
        log(f"{created} new products were added as drafts. Review them in Webflow (CMS > Catalog Products), then publish.")


def cmd_optimize_images(args) -> None:
    """Shrink every product photo on the site: download it, resize to images.MAX_PX and save as WebP, upload it to
    Webflow Assets, then point the product at the new file. Each photo is done once (remembered in
    data/optimized_images.json), so running it again only handles new photos."""
    import hashlib
    import requests
    from images import optimize, webp_name, MAX_PX, QUALITY

    token, site = env("WEBFLOW_TOKEN"), env("WEBFLOW_SITE_ID", "6ad3e12093de629792cd4c93")
    if not token:
        sys.exit("WEBFLOW_TOKEN is missing in .env (see README).")
    try:
        import PIL  # noqa: F401
    except ImportError:
        sys.exit("Pillow is missing. Run:  pip install -r requirements.txt")
    wf = Webflow(token, site)
    cache_file = DATA / "optimized_images.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    done_urls = set(cache.values())
    stats = {"photos": 0, "before": 0, "after": 0, "skipped": 0, "failed": 0}
    mode = "APPLY" if args.apply else "DRY RUN (nothing is uploaded or changed; add --apply)"
    log(f"\n{mode}: photos become WebP, max {MAX_PX}px, quality {QUALITY}\n")

    def new_url(url: str) -> str | None:
        """The optimized copy of url (uploading it if needed), or None to leave the photo as it is."""
        if not url or url in done_urls:
            return None
        if url in cache:
            return cache[url]
        try:
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            data = r.content
            small = optimize(data)
        except Exception as e:
            log(f"     ! could not read {url[-60:]}: {e}")
            stats["failed"] += 1
            return None
        if len(small) >= len(data) * 0.9:          # already small: leave it alone
            stats["skipped"] += 1
            cache[url] = url
            done_urls.add(url)
            return None
        stats["photos"] += 1
        stats["before"] += len(data)
        stats["after"] += len(small)
        if not args.apply:
            cache[url] = url + "#preview"   # dry run: count each photo once (this cache is not saved)
            return cache[url]
        name = webp_name(url)
        md5 = hashlib.md5(small).hexdigest()
        try:
            res = wf.call("POST", f"/sites/{wf.site}/assets", {"fileName": name, "fileHash": md5})
        except RuntimeError as e:
            if "assets:write" in str(e) or "missing_scopes" in str(e):
                sys.exit("\nYour Webflow API token can't upload files (it needs the Assets: Read and write permission).\n"
                         "Make a new token in Webflow: Site settings > Apps & integrations > API access > Generate API token,\n"
                         "with Assets, CMS, Ecommerce and Sites set to Read and write, and put it in .env as WEBFLOW_TOKEN.\n"
                         "Nothing was changed.")
            raise
        up = requests.post(res["uploadUrl"], data=res.get("uploadDetails") or {},
                           files={"file": (name, small, "image/webp")}, timeout=120)
        if up.status_code >= 300:
            log(f"     ! upload failed for {name}: {up.status_code} {up.text[:200]}")
            stats["failed"] += 1
            return None
        hosted = res.get("hostedUrl") or res.get("assetUrl")
        cache[url] = hosted
        done_urls.add(hosted)
        cache_file.write_text(json.dumps(cache, indent=1), encoding="utf-8")
        return hosted

    def swap(img):
        """Field value with the optimized photo, or None if nothing changes."""
        url = img.get("url") if isinstance(img, dict) else img
        nu = new_url(url)
        if not nu:
            return None
        return {"url": nu, "alt": img.get("alt")} if isinstance(img, dict) else nu

    # 1) Catalog Products (Shop and Commercial Shop grids, product pages)
    log("Reading Catalog Products...")
    items = [it for it in wf.items(TV_CATALOG_COLLECTION) if not it.get("isArchived")]
    if args.limit:
        items = items[: args.limit]
    batch: list[dict] = []

    def flush():
        if batch and args.apply:
            try:
                wf.call("PATCH", f"/collections/{TV_CATALOG_COLLECTION}/items", {"items": batch})
            except RuntimeError as e:
                log(f"     ! update failed for {len(batch)} products: {e}")
        batch.clear()

    for n, it in enumerate(items, 1):
        fd = it.get("fieldData") or {}
        change = {}
        main = fd.get("main-image")
        if main:
            m = swap(main)
            if m:
                change["main-image"] = m
        more = fd.get("more-images") or []
        if more:
            swapped = [swap(x) for x in more]
            if any(swapped):
                change["more-images"] = [s or x for s, x in zip(swapped, more)]
        if change:
            log(f"  [{n}/{len(items)}] {fd.get('name', '')[:70]}  ({len(change.get('more-images', [])) + ('main-image' in change)} photos)")
            batch.append({"id": it["id"], "fieldData": change})
            if len(batch) >= 50:
                flush()
    flush()

    # 2) Store products (Featured and Commercial picks sliders, older product pages)
    if not args.catalog_only:
        log("\nReading store products...")
        for it in wf.products():
            prod = it.get("product") or {}
            for sku in it.get("skus") or []:
                fd = sku.get("fieldData") or {}
                change = {}
                if fd.get("main-image"):
                    m = swap(fd["main-image"])
                    if m:
                        change["main-image"] = m
                if fd.get("more-images"):
                    swapped = [swap(x) for x in fd["more-images"]]
                    if any(swapped):
                        change["more-images"] = [s or x for s, x in zip(swapped, fd["more-images"])]
                if change:
                    log(f"  store: {(prod.get('fieldData') or {}).get('name', '')[:70]}")
                    if args.apply:
                        try:
                            wf.call("PATCH", f"/sites/{wf.site}/products/{prod['id']}/skus/{sku['id']}",
                                    {"sku": {"fieldData": change}})
                        except RuntimeError as e:
                            log(f"     ! could not update: {e}")

    if args.apply:
        cache_file.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    mb = lambda b: f"{b / 1048576:.1f} MB"
    log(f"\n{stats['photos']} photos {'optimized' if args.apply else 'to optimize'}: {mb(stats['before'])} -> {mb(stats['after'])}"
        f"  |  {stats['skipped']} already small  |  {stats['failed']} failed")
    if args.apply:
        log("Done. Publish the site in Webflow to put the new photos live.")


def KC_NUM(v) -> float:
    try:
        return float(re.sub(r"[^0-9.]", "", str(v or "")) or 0)
    except ValueError:
        return 0.0


def main() -> None:
    load_env()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    lg = sub.add_parser("login", help="Sign in to 21st Century and save the session")
    lg.add_argument("--manual", action="store_true", help="Open Chrome and sign in by hand instead of using .env")

    s = sub.add_parser("scrape", help="Collect products into data/products.csv")
    s.add_argument("--brands", nargs="+", help="Default: Samsung TCL Sony LG")
    s.add_argument("--limit", type=int, help="Max products per brand (good for a quick test)")
    s.add_argument("--refresh", action="store_true", help="Re-read pages already saved in data/raw")
    s.add_argument("--images", action="store_true", help="Also download product photos to data/images")
    s.add_argument("--headed", action="store_true", help="Show the browser while it works")
    s.add_argument("--all-products", action="store_true", help="Also collect mounts, soundbars, projectors, etc. (default: TVs only)")
    s.add_argument("--accessories", action="store_true",
                   help="Collect the accessory/AV brands (Sonos, Eero, Sanus, Mantel Mount, Strong, Episode, Denon, Marantz, "
                        "Yamaha, Sony projectors, Ring, Lutron, URC) and ADD them to what's already collected")
    s.add_argument("--keep-existing", action="store_true", help="Add to data/products.json instead of replacing it")

    pu = sub.add_parser("push", help="Send products to Webflow (dry run unless --apply)")
    pu.add_argument("--apply", action="store_true", help="Actually write to Webflow")
    pu.add_argument("--brands", nargs="+")
    pu.add_argument("--only-prefix", nargs="+", help="Only these 21st item-code prefixes, e.g. TVS for TVs")
    pu.add_argument("--limit", type=int, help="Only the first N products")
    pu.add_argument("--prices", choices=["on", "off"], help="Override SHOW_PRICES in .env for this run")
    pu.add_argument("--update-prices", action="store_true", help="Also overwrite prices on products already in Webflow")
    pu.add_argument("--keep-names", action="store_true", help="Don't rename products already in Webflow")
    pu.add_argument("--live", action="store_true", help="Don't mark new products as drafts")
    pu.add_argument("--no-specs", action="store_true", help="Don't create or update Tech Specs entries")
    pu.add_argument("--all-products", action="store_true", help="Also send non-TV products (default: TVs only)")
    pu.add_argument("--target", choices=["store", "cms"], default=env("PUSH_TARGET", "store") or "store",
                    help="store = Webflow store products (default), cms = Catalog Products collection (no store-item limit)")
    pu.add_argument("--tvs-only", action="store_true", help="With --target cms: send TVs only (default: every scraped product)")
    pu.add_argument("--skip-store", action="store_true", help="With --target cms: leave out TVs that are already store products")
    pu.add_argument("--no-photos", action="store_true", help="Don't add gallery photos")
    pu.add_argument("--no-icecat", action="store_true", help="Only use your photos/ folders, not Icecat")
    pu.add_argument("--refresh-photos", action="store_true", help="Replace gallery photos already in Webflow")

    oi = sub.add_parser("optimize-images", help="Shrink product photos to WebP (dry run unless --apply)")
    oi.add_argument("--apply", action="store_true", help="Actually upload the small photos and update the products")
    oi.add_argument("--limit", type=int, help="Only the first N catalog products (good for a quick test)")
    oi.add_argument("--catalog-only", action="store_true", help="Skip the store products")

    args = ap.parse_args()
    {"login": cmd_login, "scrape": cmd_scrape, "push": cmd_push, "optimize-images": cmd_optimize_images}[args.cmd](args)


if __name__ == "__main__":
    main()
