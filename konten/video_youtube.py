"""Video kanal YouTube dari jawaban API menjadi calon konten."""

from datetime import datetime
from urllib.parse import parse_qs, urlsplit

from . import waktu
from .api_youtube import POLA_ID
from .konteks_sambungan import nama_publik
from .salinan_otomatis import Postingan, Sumber

PENANDA = "Diambil otomatis dari YouTube."
TANPA_JUDUL = "Video YouTube"


def id_video(link: str) -> str | None:
    """ID video dari link YouTube; link-nya sendiri tidak pernah dipanggil."""
    try:
        bagian = urlsplit(link)
    except ValueError:
        return None
    host = (bagian.hostname or "").removeprefix("www.").removeprefix("m.")
    potongan = [p for p in bagian.path.split("/") if p]
    calon = None
    if host == "youtu.be" and potongan:
        calon = potongan[0]
    elif host == "youtube.com" and potongan[:1] == ["watch"]:
        calon = parse_qs(bagian.query).get("v", [None])[0]
    elif host == "youtube.com" and len(potongan) > 1 and potongan[0] in ("shorts", "live", "embed"):
        calon = potongan[1]
    return calon if calon and POLA_ID.fullmatch(calon) else None


def _terbit(butir: dict) -> datetime | None:
    """Waktu terbit WIB untuk video publik yang sudah tayang; selain itu None."""
    cuplikan = butir.get("snippet") or {}
    publik = (butir.get("status") or {}).get("privacyStatus") == "public"
    if not publik or cuplikan.get("liveBroadcastContent") != "none":
        return None
    try:
        terbit = datetime.fromisoformat(cuplikan["publishedAt"]).astimezone(waktu.WIB)
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return terbit if terbit <= waktu.sekarang() else None


SUMBER = Sumber("yt", PENANDA, id_video)


def postingan(butir: dict) -> Postingan | None:
    kode, terbit = butir.get("id"), _terbit(butir)
    if not terbit or not isinstance(kode, str) or not POLA_ID.fullmatch(kode):
        return None
    judul = nama_publik(butir["snippet"].get("title")) or TANPA_JUDUL
    return Postingan(kode, terbit, "soal", judul, f"https://www.youtube.com/watch?v={kode}")
