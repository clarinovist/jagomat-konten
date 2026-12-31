"""Video dan foto geser TikTok dari jawaban API menjadi calon konten."""

import re
from datetime import datetime
from urllib.parse import urlsplit

from . import waktu
from .konteks_sambungan import bilangan, caption_publik, nama_publik
from .sumber import Postingan, Sumber

POLA_ID = re.compile(r"[0-9]{5,25}")
POLA_AKUN = re.compile(r"@[A-Za-z0-9._-]{0,64}")
HOST_VIDEO = ("tiktok.com", "www.tiktok.com", "m.tiktok.com")
JENIS = ("video", "photo")
PENANDA = "Diambil otomatis dari TikTok."
TANPA_JUDUL = "Video TikTok"


def id_video(link: str) -> str | None:
    """ID dari link lengkap tiktok.com/@akun/video/ANGKA; link-nya sendiri tidak pernah dipanggil.
    Link pendek (vm./vt.) tidak memuat ID, jadi None."""
    try:
        bagian = urlsplit(link)
    except ValueError:
        return None
    potongan = [p for p in bagian.path.split("/") if p]
    if bagian.hostname not in HOST_VIDEO or len(potongan) != 3:
        return None
    akun, jenis, nomor = potongan
    sah = POLA_AKUN.fullmatch(akun) and jenis in JENIS and POLA_ID.fullmatch(nomor)
    return nomor if sah else None


SUMBER = Sumber("tt", PENANDA, id_video)


def nomor_butir(butir: dict) -> str | None:
    kode = str(butir.get("id"))
    return kode if POLA_ID.fullmatch(kode) else None


def _terbit(nilai) -> datetime | None:
    """create_time = detik epoch. None bila kosong, rusak, atau di masa depan."""
    detik = bilangan(nilai)
    if not detik:
        return None
    try:
        terbit = datetime.fromtimestamp(detik, waktu.WIB)
    except (OverflowError, OSError, ValueError):
        return None
    return terbit if terbit <= waktu.sekarang() else None


def _link(nilai, kode: str) -> str | None:
    """share_url tanpa query, hanya bila memang menunjuk video itu."""
    if not isinstance(nilai, str) or id_video(nilai) != kode:
        return None
    bagian = urlsplit(nilai)
    return f"https://{bagian.hostname}{bagian.path}"


def link_asing(butir: dict) -> bool:
    """True bila ID dan waktunya sah tetapi link-nya tidak terbaca: bentuk jawaban yang tidak dikenal."""
    kode = nomor_butir(butir)
    if not kode or not _terbit(butir.get("create_time")):
        return False
    return _link(butir.get("share_url"), kode) is None


def postingan(butir: dict) -> Postingan | None:
    """None bila ID, waktu, atau link-nya tidak terbaca."""
    kode, terbit = nomor_butir(butir), _terbit(butir.get("create_time"))
    link = _link(butir.get("share_url"), kode) if kode else None
    if not terbit or not link:
        return None
    caption = caption_publik(butir.get("video_description")) or caption_publik(butir.get("title"))
    return Postingan(
        kode=kode, terbit=terbit, bentuk="feed" if "/photo/" in link else "reels",
        judul=nama_publik(caption.split("\n")[0]) or TANPA_JUDUL, caption=caption, link=link)
