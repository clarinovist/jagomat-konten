"""R2 sebagai salinan. Disk tetap sumber utama: tidak ada berkas di disk yang dihapus di sini.
Di R2 hanya dihapus kunci yang memang dihapus di dashboard (antrean r2_hapus) dan cadangan
basis data yang sudah terlalu lama."""

import io
import os
import re
import secrets
import sqlite3
from contextlib import closing

from . import db, waktu
from .galat import GalatLayanan
from .konteks_sambungan import Konteks, Tarikan
from .s3 import KlienS3

AWALAN_BERKAS = "berkas/"
POLA_CADANGAN = re.compile(r"db/konten-[0-9]{4}-[0-9]{2}-[0-9]{2}\.db")
CADANGAN_DISIMPAN = 30
GAGAL_BERUNTUN_MAKS = 3
ISI_UJI = b"uji sambungan dashboard konten\n"


def _uji(klien: KlienS3) -> None:
    """Tulis, baca, hapus satu objek kecil."""
    nama = f"uji/{secrets.token_hex(8)}"
    klien.tulis(nama, io.BytesIO(ISI_UJI))
    isi = klien.baca(nama)
    klien.hapus(nama)
    if isi != ISI_UJI:
        raise GalatLayanan("jawaban")


def _hapus_tertunda(k: Konteks, klien: KlienS3) -> None:
    with db.sambungan(k.jalur_db) as con:
        for baris in con.execute("SELECT kunci FROM r2_hapus").fetchall():
            if k.berhenti.is_set():
                return
            nama = baris["kunci"]
            if not con.execute("SELECT 1 FROM berkas WHERE kunci = ?", (nama,)).fetchone():
                klien.hapus(AWALAN_BERKAS + nama)
            con.execute("DELETE FROM r2_hapus WHERE kunci = ?", (nama,))


def _dirujuk(k: Konteks) -> dict[str, int]:
    with db.sambungan(k.jalur_db) as con:
        baris = con.execute("SELECT kunci, MAX(ukuran) AS ukuran FROM berkas GROUP BY kunci")
        return {b["kunci"]: b["ukuran"] for b in baris}


def _salin_berkas(k: Konteks, klien: KlienS3) -> tuple[dict, str]:
    """Salin yang belum ada di R2 (atau ukurannya beda). Kembalikan hitungan dan kode galat."""
    dirujuk, ada = _dirujuk(k), klien.daftar(AWALAN_BERKAS)
    kurang = [n for n, ukuran in dirujuk.items() if ada.get(AWALAN_BERKAS + n) != ukuran]
    tersalin, galat, beruntun = len(dirujuk) - len(kurang), "", 0
    for nama in kurang:
        if k.berhenti.is_set() or beruntun >= GAGAL_BERUNTUN_MAKS:
            break
        try:
            with k.penyimpanan.buka(nama) as sumber:
                klien.tulis(AWALAN_BERKAS + nama, sumber)
        except FileNotFoundError:  # dilepas selagi menyalin
            continue
        except GalatLayanan as kejadian:
            galat, beruntun = kejadian.kode, beruntun + 1
            continue
        tersalin, beruntun = tersalin + 1, 0
    return {"tersalin": tersalin, "total": len(dirujuk)}, galat


def _potret(k: Konteks, klien: KlienS3, nama: str) -> None:
    """Salinan konten.db yang konsisten (backup API), diunggah lalu dibuang."""
    sementara = k.dir_data / f".cadangan-{secrets.token_hex(8)}.db"
    os.close(os.open(sementara, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    try:
        with closing(sqlite3.connect(k.jalur_db)) as asal, closing(sqlite3.connect(sementara)) as tujuan:
            asal.backup(tujuan)
        with open(sementara, "rb") as sumber:
            klien.tulis(nama, sumber)
    finally:
        sementara.unlink(missing_ok=True)


def _cadangkan(k: Konteks, klien: KlienS3) -> str:
    """Satu cadangan per hari, simpan 30 terakhir. Kembalikan tanggal cadangan terbaru."""
    hari_ini = f"db/konten-{waktu.hari_ini()}.db"
    ada = {n for n in klien.daftar("db/") if POLA_CADANGAN.fullmatch(n)}
    if hari_ini not in ada:
        _potret(k, klien, hari_ini)
    urut = sorted(ada | {hari_ini}, reverse=True)
    for lama in urut[CADANGAN_DISIMPAN:]:
        klien.hapus(lama)
    return urut[0].removeprefix("db/konten-").removesuffix(".db")


def ambil(k: Konteks, kunci, lapor) -> Tarikan:
    klien = KlienS3(k.jaringan, kunci)
    _uji(klien)
    lapor(kunci.bucket)
    _hapus_tertunda(k, klien)
    hitungan, galat = _salin_berkas(k, klien)
    data = {**hitungan, "cadangan": _cadangkan(k, klien)}
    return Tarikan(identitas=kunci.bucket, data=data, galat=galat)


def pulihkan(k: Konteks, kunci, nama: str, ukuran: int) -> bool:
    """Berkas yang hilang di disk diambil lagi dari R2. False bila tidak bisa."""
    klien = KlienS3(k.jaringan, kunci)
    try:
        k.penyimpanan.pulihkan(
            nama, ukuran, lambda tujuan: klien.unduh(AWALAN_BERKAS + nama, tujuan, ukuran))
    except (GalatLayanan, OSError, ValueError):
        return False
    return True
