"""Bank konten: ide dan referensi."""

from . import db, layanan_aturan, waktu
from . import validasi as v
from .galat import Galat, tidak_ada

SPEK_BANK = {
    "jenis": v.pilihan("ide", "ref"),
    "judul": v.teks(200, wajib=True),
    "catatan": v.teks(5000),
    "link": v.tautan,
    "bentuk": v.atau_null(v.pilihan(*v.BENTUK)),
    "platform": v.atau_null(v.pilihan(*v.PLATFORM)),
    "asal": v.teks(50),
    "kelompok": v.teks(50),
}


def _bersih_baru(data: dict) -> dict:
    return v.bersihkan(data, SPEK_BANK, wajib=("jenis", "judul"))


def _tulis(con, bersih: dict) -> int:
    return db.sisipkan(con, "bank", {**bersih, "dibuat": waktu.hari_ini()})


def sisipkan(con, data: dict) -> int:
    """Di dalam transaksi pemanggil. Dipakai impor: aturan wajib isi tidak diterapkan."""
    return _tulis(con, _bersih_baru(data))


def _periksa_wajib(con, butir: dict) -> None:
    aturan = layanan_aturan.baca(con, "bank")
    if butir["jenis"] == "ide" and aturan["ide_wajib_catatan"] and not butir.get("catatan"):
        raise Galat(400, "catatan: wajib diisi untuk ide baru.")
    if butir["jenis"] == "ref" and aturan["ref_wajib_link"] and not butir.get("link"):
        raise Galat(400, "link: wajib diisi untuk referensi baru.")


def buat(con, saya, data: dict) -> None:
    asal = "Claude" if saya.peran == "token" else "Tim"
    bersih = _bersih_baru({"asal": asal, **data})
    with db.transaksi(con):
        _periksa_wajib(con, bersih)
        _tulis(con, bersih)


def ubah(con, bank_id: int, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_BANK)
    with db.transaksi(con):
        _pastikan(con, bank_id)
        db.perbarui(con, "bank", bersih, {"id": bank_id})


def hapus(con, bank_id: int) -> None:
    with db.transaksi(con):
        _pastikan(con, bank_id)
        con.execute("DELETE FROM bank WHERE id = ?", (bank_id,))


def _pastikan(con, bank_id: int) -> None:
    if not con.execute("SELECT 1 FROM bank WHERE id = ?", (bank_id,)).fetchone():
        raise tidak_ada("Butir bank konten")
