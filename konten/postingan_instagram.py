"""Postingan Instagram (Reels, foto, carousel) dari jawaban API menjadi calon konten."""

import re
from datetime import datetime
from urllib.parse import urlsplit

from . import waktu
from .konteks_sambungan import nama_publik
from .salinan_otomatis import Postingan, Sumber

POLA_KODE = re.compile(r"[A-Za-z0-9_-]{5,64}")
PENANDA = "Diambil otomatis dari Instagram."
TANPA_JUDUL = "Postingan Instagram"
CAPTION_MAKS = 5000


def kode_media(link: str) -> str | None:
    """Shortcode dari link post atau reel; link-nya sendiri tidak pernah dipanggil."""
    try:
        bagian = urlsplit(link)
    except ValueError:
        return None
    if (bagian.hostname or "").removeprefix("www.") != "instagram.com":
        return None
    potongan = [p for p in bagian.path.split("/") if p]
    for awal, kode in zip(potongan, potongan[1:]):
        if awal in ("p", "reel", "reels", "tv") and POLA_KODE.fullmatch(kode):
            return kode
    return None


SUMBER = Sumber("ig", PENANDA, kode_media)


def kode_butir(butir: dict) -> str | None:
    kode = butir.get("shortcode") or kode_media(str(butir.get("permalink")))
    return kode if isinstance(kode, str) and POLA_KODE.fullmatch(kode) else None


def waktu_wib(nilai) -> datetime | None:
    try:
        return datetime.strptime(nilai, "%Y-%m-%dT%H:%M:%S%z").astimezone(waktu.WIB)
    except (ValueError, TypeError, OverflowError):
        return None


def _caption(nilai) -> str:
    """Baris baru dipertahankan; huruf kendali lain dibuang."""
    if not isinstance(nilai, str):
        return ""
    return "".join(c for c in nilai if c == "\n" or c.isprintable()).strip()[:CAPTION_MAKS]


def _reels(butir: dict) -> bool:
    jenis = butir.get("media_product_type")
    return jenis == "REELS" if jenis else butir.get("media_type") == "VIDEO"


def postingan(butir: dict) -> Postingan | None:
    """None bila kode atau waktunya tidak terbaca. Judul diambil dari baris pertama caption."""
    kode, terbit = kode_butir(butir), waktu_wib(butir.get("timestamp"))
    if not kode or not terbit or terbit > waktu.sekarang():
        return None
    caption, reels = _caption(butir.get("caption")), _reels(butir)
    return Postingan(
        kode=kode, terbit=terbit, bentuk="reels" if reels else "feed",
        judul=nama_publik(caption.split("\n")[0]) or TANPA_JUDUL, caption=caption,
        link=f"https://www.instagram.com/{'reel' if reels else 'p'}/{kode}/")
