"""Konten dan tayangannya per platform. Satu konten = satu jadwal."""

import re

from . import berkas, db, layanan_aturan, syarat_tayang
from . import validasi as v
from .galat import Galat, tidak_ada

AWALAN_KODE = {"reels": "R", "feed": "F", "soal": "Y"}

SPEK_KONTEN = {
    "judul": v.teks(200, wajib=True),
    "bentuk": v.pilihan(*v.BENTUK),
    "tgl": v.atau_null(v.tanggal),
    "jam": v.jam,
    "caption": v.teks(5000),
    "pin": v.teks(2000),
    "tags": v.teks(1000),
    "catatan": v.teks(5000),
    "kelompok": v.teks(50),
}
SPEK_BARU = {
    **SPEK_KONTEN,
    "platform": v.daftar(v.pilihan(*v.PLATFORM), minimum=1, maks=3),
    "bank_id": v.atau_null(v.bulat(1)),
}
SPEK_TAYANG = {
    "status": v.pilihan(*v.STATUS),
    "link": v.tautan,
    "caption": v.atau_null(v.teks(5000)),
    "pin": v.atau_null(v.teks(2000)),
    "alasan": v.teks(2000),
}


def kode_baru(con, bentuk: str) -> str:
    """Nomor berikutnya untuk awalan itu, termasuk yang sudah diarsipkan."""
    awalan = AWALAN_KODE[bentuk]
    pola = re.compile(awalan + r"([0-9]+)")
    cocok = (pola.fullmatch(b["kode"]) for b in con.execute("SELECT kode FROM konten"))
    return f"{awalan}{max((int(c.group(1)) for c in cocok if c), default=0) + 1}"


def _periksa_platform(bentuk: str, platform) -> None:
    if "yt" in platform and bentuk != "soal":
        raise Galat(400, "YouTube hanya untuk video soal.")


def sisipkan(con, kolom: dict, platform: list) -> int:
    """Di dalam transaksi pemanggil. kolom sudah divalidasi dan memuat kode serta bentuk.
    jam dan tags yang tidak dikirim diambil dari aturan jadwal."""
    _periksa_platform(kolom["bentuk"], platform)
    bawaan = layanan_aturan.bawaan_konten(con, kolom["bentuk"])
    konten_id = db.sisipkan(con, "konten", {**bawaan, **kolom})
    for satu in dict.fromkeys(platform):
        db.sisipkan(con, "tayang", {"konten_id": konten_id, "platform": satu})
    return konten_id


def buat(con, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_BARU, wajib=("judul", "bentuk", "platform"))
    platform = bersih.pop("platform")
    bank_id = bersih.pop("bank_id", None)
    with db.transaksi(con):
        dari_bank = {} if bank_id is None else {"kelompok": _pakai_bank(con, bank_id)}
        sisipkan(con, {**dari_bank, **bersih, "kode": kode_baru(con, bersih["bentuk"])}, platform)


def _pakai_bank(con, bank_id: int) -> str:
    """Ide yang dijadwalkan keluar dari bank; referensi tetap tinggal. Kembalikan kelompoknya."""
    butir = con.execute("SELECT jenis, kelompok FROM bank WHERE id = ?", (bank_id,)).fetchone()
    if not butir:
        raise tidak_ada("Ide di bank konten")
    if butir["jenis"] == "ide":
        con.execute("DELETE FROM bank WHERE id = ?", (bank_id,))
    return butir["kelompok"]


def pastikan_ada(con, konten_id: int) -> None:
    if not con.execute("SELECT 1 FROM konten WHERE id = ? AND arsip = 0", (konten_id,)).fetchone():
        raise tidak_ada("Konten")


def pastikan_tayang(con, konten_id: int, platform: str) -> None:
    pastikan_ada(con, konten_id)
    sql = "SELECT 1 FROM tayang WHERE konten_id = ? AND platform = ?"
    if not con.execute(sql, (konten_id, platform)).fetchone():
        raise Galat(404, "Konten ini belum dipasang di platform itu.")


def ubah(con, konten_id: int, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_KONTEN)
    with db.transaksi(con):
        pastikan_ada(con, konten_id)
        if "bentuk" in bersih:
            dipakai = con.execute("SELECT platform FROM tayang WHERE konten_id = ?", (konten_id,))
            _periksa_platform(bersih["bentuk"], [b["platform"] for b in dipakai])
        db.perbarui(con, "konten", bersih, {"id": konten_id})


def arsipkan(con, konten_id: int) -> None:
    with db.transaksi(con):
        pastikan_ada(con, konten_id)
        db.perbarui(con, "konten", {"arsip": 1}, {"id": konten_id})


def atur_tayang(con, konten_id: int, platform: str, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_TAYANG)
    with db.transaksi(con):
        pastikan_ada(con, konten_id)
        bentuk = con.execute("SELECT bentuk FROM konten WHERE id = ?", (konten_id,)).fetchone()["bentuk"]
        _periksa_platform(bentuk, (platform,))
        syarat_tayang.periksa(con, konten_id, platform, bersih)
        sql = "INSERT OR IGNORE INTO tayang (konten_id, platform) VALUES (?, ?)"
        con.execute(sql, (konten_id, platform))
        db.perbarui(con, "tayang", bersih, {"konten_id": konten_id, "platform": platform})


def lepas_tayang(con, penyimpanan, konten_id: int, platform: str) -> None:
    with db.transaksi(con):
        pastikan_tayang(con, konten_id, platform)
        sql = "SELECT platform, status FROM tayang WHERE konten_id = ?"
        semua = {b["platform"]: b["status"] for b in con.execute(sql, (konten_id,))}
        if len(semua) <= 1:
            raise Galat(409, "Konten harus punya minimal satu platform.")
        if semua[platform] == "Sudah tayang":
            raise Galat(409, "Yang sudah tayang tidak bisa dilepas.")
        con.execute("DELETE FROM tayang WHERE konten_id = ? AND platform = ?", (konten_id, platform))
        kunci = berkas.lepas(con, "konten_id = ? AND platform = ?", (konten_id, platform))
    berkas.bersihkan(con, penyimpanan, kunci)
