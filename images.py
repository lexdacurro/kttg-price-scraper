"""Make product photos small and fast: resize to MAX_PX and save as WebP.

Used by `python kirk_sync.py optimize-images`. Needs Pillow (pip install -r requirements.txt).

Author: Alexe Dacurro
"""
from __future__ import annotations

__author__ = "Alexe Dacurro"

import io
from pathlib import Path

MAX_PX = 800      # longest side, in pixels (cards show ~190-300px, the product page up to ~550px, 2x for sharp screens)
QUALITY = 80      # WebP quality, 0-100


def optimize(data: bytes, max_px: int = MAX_PX, quality: int = QUALITY) -> bytes:
    """Return the photo as a WebP no larger than max_px on its longest side. Keeps transparency."""
    from PIL import Image, ImageOps

    im = Image.open(io.BytesIO(data))
    im = ImageOps.exif_transpose(im)
    if im.mode in ("P", "LA") or (im.mode == "RGBA" and im.getextrema()[3][0] < 255):
        im = im.convert("RGBA")          # keep real transparency
    else:
        im = im.convert("RGB")           # drop an alpha channel that's fully opaque
    im.thumbnail((max_px, max_px), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, "WEBP", quality=quality, method=6)
    return out.getvalue()


def webp_name(url: str) -> str:
    """Original file name with a .webp ending, without Webflow's id prefix."""
    name = Path(url.split("?")[0]).name
    name = name.split("_", 1)[1] if "_" in name and len(name.split("_", 1)[0]) == 24 else name
    return Path(name).stem[:80] + ".webp"
