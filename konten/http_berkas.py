"""Sajian berkas statis dan lampiran (dengan Range)."""

import re
from pathlib import Path
from urllib.parse import quote, unquote

from .galat import Galat, tidak_ada

POTONGAN = 64 * 1024
TIPE_STATIS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".webmanifest": "application/manifest+json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".ttf": "font/ttf",
    ".woff2": "font/woff2",
}


def jalur_statis(akar: Path, jalur: str) -> Path | None:
    """Jalur berkas di dalam akar, atau None bila tidak boleh disajikan."""
    bagian = ["index.html"] if jalur == "/" else unquote(jalur).removeprefix("/").split("/")
    buruk = any(not b or b.startswith(".") or "\\" in b or "\x00" in b for b in bagian)
    if buruk or Path(bagian[-1]).suffix.lower() not in TIPE_STATIS:
        return None
    try:
        akar = akar.resolve()
        target = akar.joinpath(*bagian).resolve()
        return target if target.is_relative_to(akar) and target.is_file() else None
    except (OSError, ValueError):
        return None


def kirim_statis(penangan, akar: Path, jalur: str) -> None:
    target = jalur_statis(akar, jalur)
    if target is None:
        raise tidak_ada("Halaman")
    tipe = TIPE_STATIS[target.suffix.lower()]
    penangan.kirim(200, target.read_bytes(), tipe, (("Cache-Control", "no-cache"),))


def tafsir_range(kepala: str | None, ukuran: int) -> tuple[int, int] | None:
    """(awal, akhir) inklusif, None untuk kirim utuh, atau Galat 416."""
    if not kepala or not kepala.startswith("bytes=") or "," in kepala:
        return None
    cocok = re.fullmatch(r"([0-9]{0,15})-([0-9]{0,15})", kepala[6:].strip())
    if not cocok or cocok.group(0) == "-":
        raise Galat(416, "Rentang berkas tidak sah.")
    awal_teks, akhir_teks = cocok.groups()
    if not awal_teks:
        ekor = int(akhir_teks)
        awal, akhir = max(ukuran - ekor, 0), ukuran - 1 if ekor else -1
    else:
        awal = int(awal_teks)
        akhir = min(int(akhir_teks), ukuran - 1) if akhir_teks else ukuran - 1
    if awal >= ukuran or awal > akhir:
        raise Galat(416, "Rentang berkas tidak sah.")
    return awal, akhir


def _kepala_berkas(baris, unduh: bool) -> tuple:
    cara = "attachment" if unduh else "inline"
    nama = quote(baris["nama"], safe="", errors="replace")
    return (
        ("Content-Type", baris["tipe"]),
        ("Content-Disposition", f"{cara}; filename*=UTF-8''{nama}"),
        ("Accept-Ranges", "bytes"),
        ("Cache-Control", "private, max-age=3600"),
    )


def _buka(penyimpanan, baris, awal: int, pulihkan):
    """Berkas yang hilang di disk dicoba diambil dari salinannya dulu."""
    try:
        return penyimpanan.buka(baris["kunci"], awal)
    except FileNotFoundError:
        if not pulihkan(baris["kunci"], baris["ukuran"]):
            raise tidak_ada("Isi berkas") from None
    return penyimpanan.buka(baris["kunci"], awal)


def kirim_berkas(penangan, con, penyimpanan, berkas_id: int, unduh: bool, pulihkan) -> None:
    baris = con.execute("SELECT * FROM berkas WHERE id = ?", (berkas_id,)).fetchone()
    if not baris:
        raise tidak_ada("Berkas")
    ukuran = baris["ukuran"]
    try:
        rentang = tafsir_range(penangan.headers.get("Range"), ukuran)
    except Galat as galat:
        header = (("Content-Range", f"bytes */{ukuran}"),)
        penangan.kirim_json(galat.status, {"galat": galat.pesan}, header)
        return
    awal, akhir = rentang or (0, ukuran - 1)
    header = (*_kepala_berkas(baris, unduh), ("Content-Length", str(akhir - awal + 1)))
    if rentang:
        header = (*header, ("Content-Range", f"bytes {awal}-{akhir}/{ukuran}"))
    with _buka(penyimpanan, baris, awal, pulihkan) as sumber:
        penangan.mulai_balasan(206 if rentang else 200, header)
        _alirkan(penangan, sumber, akhir - awal + 1)


def _alirkan(penangan, sumber, jumlah: int) -> None:
    """Peramban (terutama Safari) lazim memutus di tengah; itu bukan galat."""
    try:
        while jumlah > 0:
            data = sumber.read(min(POTONGAN, jumlah))
            if not data:
                break
            penangan.wfile.write(data)
            jumlah -= len(data)
    except (ConnectionError, TimeoutError):
        penangan.close_connection = True
    if jumlah:
        penangan.close_connection = True
