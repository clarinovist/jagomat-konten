"""Token TikTok (data/token-tiktok.json, 0600). Token akses hanya berlaku 2 jam, dan setiap
penyegaran bisa mengganti refresh token sekaligus mematikan yang lama. Berkas ini tidak disalin ke R2."""

import hashlib
import json
import re
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from . import api_tiktok, berkas_rahasia, waktu
from .galat import GalatLayanan
from .konteks_sambungan import Konteks, bilangan

NAMA = "token-tiktok.json"
# Token TikTok memuat "!" dan "*": semua huruf ASCII yang tampak, jadi tetap aman di header.
POLA_TOKEN = re.compile(r"[!-~]{10,4096}")
HARI_DETIK = 24 * 60 * 60
SISA_AKSES = 5 * 60
INGATKAN_SEBELUM = 14 * HARI_DETIK


@dataclass(frozen=True, repr=False)
class Token:
    asal: str  # sha256 client key yang dipakai saat memberi izin
    akses: str
    akses_habis: int
    segar: str
    segar_habis: int

    def __repr__(self) -> str:
        return "<Token tersamar>"


def asal(kunci: str) -> str:
    return hashlib.sha256(kunci.encode("utf-8")).hexdigest()


def _token_sah(nilai) -> bool:
    return isinstance(nilai, str) and bool(POLA_TOKEN.fullmatch(nilai))


def _baca(jalur: Path) -> Token | None:
    try:
        token = Token(**json.loads(jalur.read_text("utf-8")))
        sah = (_token_sah(token.akses) and _token_sah(token.segar)
               and type(token.akses_habis) is int and type(token.segar_habis) is int)
        return token if sah else None
    except (OSError, ValueError, TypeError, RecursionError):
        return None


def simpan(dir_data: Path, token: Token) -> None:
    berkas_rahasia.tulis_json(dir_data / NAMA, asdict(token))


def dari_jawaban(jawab: dict, asal_kunci: str, kini: int, lama: Token | None = None) -> Token:
    """Refresh token atau umurnya yang tidak sah di jawaban diganti milik token lama."""
    akses, segar = jawab.get("access_token"), jawab.get("refresh_token")
    umur_segar = bilangan(jawab.get("refresh_expires_in"))
    segar = segar if _token_sah(segar) else (lama.segar if lama else None)
    segar_habis = kini + umur_segar if umur_segar else (lama.segar_habis if lama else None)
    if not _token_sah(akses) or segar is None or segar_habis is None:
        raise GalatLayanan("jawaban")
    return Token(asal_kunci, akses, kini + (bilangan(jawab.get("expires_in")) or 0), segar, segar_habis)


def _segarkan(k: Konteks, kunci, lama: Token, kini: int) -> Token:
    """Disimpan sebelum dipakai: refresh token lama bisa sudah mati."""
    jawab = api_tiktok.minta_token(k.jaringan, {
        "client_key": kunci.kunci, "client_secret": kunci.rahasia,
        "grant_type": "refresh_token", "refresh_token": lama.segar})
    baru = dari_jawaban(jawab, lama.asal, kini, lama)
    simpan(k.dir_data, baru)
    return baru


def _peringatan(token: Token, kini: int) -> str:
    if token.segar_habis - kini > INGATKAN_SEBELUM:
        return ""
    return f"izin_habis:{datetime.fromtimestamp(token.segar_habis, waktu.WIB).date().isoformat()}"


def akses(k: Konteks, kunci) -> tuple[str, str]:
    """(token akses yang dipakai, peringatan). Izin dari client key lain dianggap tidak ada."""
    kini = int(time.time())
    token = _baca(k.dir_data / NAMA)
    if not token or token.asal != asal(kunci.kunci):
        raise GalatLayanan("izin_tiktok")
    if token.akses_habis - kini <= SISA_AKSES:
        token = _segarkan(k, kunci, token, kini)
    return token.akses, _peringatan(token, kini)
