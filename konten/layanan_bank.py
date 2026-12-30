"""Bank konten: ide dan referensi."""

from . import db
from . import validasi as v
from .galat import tidak_ada

SPEK_BANK = {
    "jenis": v.pilihan("ide", "ref"),
    "judul": v.teks(200, wajib=True),
    "catatan": v.teks(5000),
    "link": v.tautan,
    "bentuk": v.atau_null(v.pilihan(*v.BENTUK)),
    "platform": v.atau_null(v.pilihan(*v.PLATFORM)),
    "asal": v.teks(50),
}


def sisipkan(con, data: dict) -> int:
    """Di dalam transaksi pemanggil."""
    return db.sisipkan(con, "bank", v.bersihkan(data, SPEK_BANK, wajib=("jenis", "judul")))


def buat(con, saya, data: dict) -> None:
    asal = "Claude" if saya.peran == "token" else "Tim"
    with db.transaksi(con):
        sisipkan(con, {"asal": asal, **data})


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
