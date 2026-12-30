"""Catatan evaluasi mingguan."""

from . import db
from . import validasi as v
from .galat import Galat, tidak_ada
from .layanan_konten import pastikan_ada

SPEK_EVALUASI = {
    "dari": v.tanggal,
    "sampai": v.tanggal,
    "kelompok": v.pilihan(*v.PLATFORM, "umum"),
    "konten_id": v.atau_null(v.bulat(1)),
    "alasan": v.teks(2000),
    "ide": v.teks(2000),
}


def buat(con, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_EVALUASI, wajib=("dari", "sampai", "kelompok"))
    if bersih["dari"] > bersih["sampai"]:
        raise Galat(400, "Tanggal awal tidak boleh setelah tanggal akhir.")
    with db.transaksi(con):
        if bersih.get("konten_id") is not None:
            pastikan_ada(con, bersih["konten_id"])
        db.sisipkan(con, "evaluasi", bersih)


def hapus(con, evaluasi_id: int) -> None:
    with db.transaksi(con):
        if not con.execute("DELETE FROM evaluasi WHERE id = ?", (evaluasi_id,)).rowcount:
            raise tidak_ada("Evaluasi")
