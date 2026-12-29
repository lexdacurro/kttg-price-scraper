"""Extra product photos (the gallery) for each TV.

Where photos come from, in this order:
  1. Your own folder:  photos/<Brand>/<Series>/  (e.g. photos/Samsung/S90F/1.jpg)
     A folder covers every size in that series. Name it with any part of the model
     number that all sizes share: S90F, QN90F, C5, XR80, QM8K. A folder named with a
     full model number (OLED65C5PUA) covers just that one TV and wins over a series folder.
  2. Open Icecat (free), looked up by brand + model number.
  3. Nothing: the TV keeps its single 21st Century photo.

Author: Alexe Dacurro
"""
from __future__ import annotations

__author__ = "Lex Dacs"

import hashlib
import json
import re
from pathlib import Path

PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def norm(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


def sizeless(pn: str) -> str:
    """QN65S90FAFXZA -> QNS90FAFXZA, OLED65C5PUA -> OLEDC5PUA, 65QM8K -> QM8K, K-65XR80 -> KXR80."""
    return re.sub(r"(?<!\d)(3[2-9]|[4-9]\d|1[01]\d)(?!\d)", "", norm(pn), count=1)


def series_guess(pn: str) -> str:
    """A short, human-friendly series name for the report (not used for matching)."""
    s = sizeless(pn)
    s = re.sub(r"^(QN|UN|KQ|OLED|XR|K|HZ|SQ)", "", s)
    return re.sub(r"(PUA|AUA|PSA|AUD|PUB|AFXZA|FXZA|BFXZA|FXZC|UXZA)$", "", s) or s


def folder_photos(root: Path, brand: str, pn: str) -> tuple[list[Path], str]:
    base = root / brand
    if not base.is_dir():
        # also accept lowercase/other casing of the brand folder
        base = next((d for d in root.iterdir() if d.is_dir() and d.name.lower() == brand.lower()), None) if root.is_dir() else None
        if not base:
            return [], ""
    full, short = norm(pn), sizeless(pn)
    best, best_len = None, 0
    for d in base.iterdir():
        if not d.is_dir():
            continue
        key = norm(d.name).replace(norm(brand), "", 1) or norm(d.name)
        if len(key) < 2:
            continue
        if key == full:
            best, best_len = d, 10_000
            break
        if (key in full or key in short) and len(key) > best_len:
            best, best_len = d, len(key)
    if not best:
        return [], ""
    files = sorted((f for f in best.iterdir() if f.suffix.lower() in PHOTO_EXT), key=lambda f: f.name.lower())
    return files, best.name


class Icecat:
    def __init__(self, user: str, cache_file: Path, session=None):
        import requests

        self.user = user or "openicecat-live"
        self.cache_file = cache_file
        self.cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
        self.s = session or requests.Session()

    def save(self) -> None:
        self.cache_file.write_text(json.dumps(self.cache, indent=1), encoding="utf-8")

    def gallery(self, brand: str, pn: str) -> list[str]:
        key = f"{brand}|{pn}".lower()
        if key in self.cache:
            return self.cache[key]
        urls: list[str] = []
        for code in dict.fromkeys([pn, re.sub(r"[^A-Za-z0-9]", "", pn)]):
            try:
                r = self.s.get("https://live.icecat.biz/api", timeout=30, params={
                    "lang": "EN", "shopname": self.user, "Brand": brand, "ProductCode": code, "content": "gallery"})
                if r.status_code != 200:
                    continue
                for g in (r.json().get("data") or {}).get("Gallery") or []:
                    u = g.get("Pic") or g.get("Pic500x500") or g.get("LowPic")
                    if u and u not in urls:
                        urls.append(u)
                if urls:
                    break
            except Exception:
                continue
        self.cache[key] = urls
        return urls


class Uploader:
    """Uploads your own photo files to Webflow Assets once, remembering them in data/uploaded_photos.json."""

    def __init__(self, wf, cache_file: Path):
        self.wf = wf
        self.cache_file = cache_file
        self.cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}

    def url(self, path: Path) -> str:
        import requests

        data = path.read_bytes()
        md5 = hashlib.md5(data).hexdigest()
        if md5 in self.cache:
            return self.cache[md5]
        res = self.wf.call("POST", f"/sites/{self.wf.site}/assets", {"fileName": path.name, "fileHash": md5})
        details = res.get("uploadDetails") or {}
        up = requests.post(res["uploadUrl"], data=details, files={"file": (path.name, data)}, timeout=120)
        if up.status_code >= 300:
            raise RuntimeError(f"photo upload failed for {path.name}: {up.status_code} {up.text[:200]}")
        url = res.get("hostedUrl") or res.get("assetUrl")
        self.cache[md5] = url
        self.cache_file.write_text(json.dumps(self.cache, indent=1), encoding="utf-8")
        return url
