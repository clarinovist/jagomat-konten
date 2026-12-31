"""Izin YouTube Analytics (data/token-youtube.json, 0600). Hanya refresh token yang disimpan; token akses
diminta baru di setiap tarikan. Berkas ini tidak disalin ke R2."""

import hashlib
import json
import re
from pathlib import Path

from . import api_analitik, berkas_rahasia
from .galat import GalatLayanan
from .konteks_sambungan import Konteks

NAMA = "token-youtube.json"
POLA_TOKEN = re.compile(r"[!-~]{10,4096}")


def asal(kunci) -> str:
    """Izin hanya berlaku untuk client yang memintanya."""
    return hashlib.sha256(kunci.id_klien.encode("utf-8")).hexdigest()


def token_sah(nilai) -> bool:
    return isinstance(nilai, str) and bool(POLA_TOKEN.fullmatch(nilai))


def simpan(dir_data: Path, kunci, segar: str) -> None:
    berkas_rahasia.tulis_json(dir_data / NAMA, {"asal": asal(kunci), "segar": segar})


def _baca(dir_data: Path, kunci) -> str:
    try:
        isi = json.loads((dir_data / NAMA).read_text("utf-8"))
        if isi["asal"] == asal(kunci) and token_sah(isi["segar"]):
            return isi["segar"]
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        pass
    raise GalatLayanan("izin_analitik")


def akses(k: Konteks, kunci) -> str:
    jawab = api_analitik.minta_token(k.jaringan, {
        "client_id": kunci.id_klien, "client_secret": kunci.rahasia,
        "grant_type": "refresh_token", "refresh_token": _baca(k.dir_data, kunci)})
    if not token_sah(jawab.get("access_token")):
        raise GalatLayanan("jawaban")
    return jawab["access_token"]
