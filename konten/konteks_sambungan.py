"""Yang dibutuhkan tiap tarikan dari layanan luar, dan bentuk hasilnya."""

import threading
from dataclasses import dataclass, field
from pathlib import Path

IDENTITAS_MAKS = 100
CAPTION_MAKS = 5000


@dataclass(frozen=True)
class Konteks:
    jaringan: object
    jalur_db: Path
    dir_data: Path
    penyimpanan: object
    berhenti: threading.Event


@dataclass(frozen=True)
class Tarikan:
    identitas: str = ""
    data: dict = field(default_factory=dict)
    galat: str = ""  # kode galat untuk sebagian data yang gagal
    peringatan: str = ""


def nama_publik(nilai) -> str:
    """Nama kanal atau akun dari luar: hanya huruf yang bisa dicetak, panjangnya dibatasi."""
    if not isinstance(nilai, str):
        return ""
    return "".join(c for c in nilai if c.isprintable()).strip()[:IDENTITAS_MAKS]


def caption_publik(nilai) -> str:
    """Caption dari luar: baris baru dipertahankan, huruf kendali lain dibuang."""
    if not isinstance(nilai, str):
        return ""
    return "".join(c for c in nilai if c == "\n" or c.isprintable()).strip()[:CAPTION_MAKS]


def bilangan(nilai) -> int | None:
    """Bilangan bulat >= 0 dari angka atau teks angka; selain itu None."""
    if isinstance(nilai, str) and nilai.isascii() and nilai.isdigit() and len(nilai) <= 13:
        nilai = int(nilai)
    return nilai if type(nilai) is int and 0 <= nilai <= 10**12 else None


def daftar_objek(nilai) -> list[dict]:
    """Hanya butir berbentuk objek dari daftar jawaban luar."""
    return [b for b in nilai if isinstance(b, dict)] if isinstance(nilai, list) else []
