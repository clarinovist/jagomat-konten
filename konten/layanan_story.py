"""Story Instagram: satu baris per tanggal, dibuat saat pertama kali diisi."""

from . import db, layanan_pengaturan
from . import validasi as v

SPEK_STORY = {
    "jam": v.jam,
    "tema": v.teks(200),
    "catatan": v.teks(5000),
    "status": v.pilihan(*v.STATUS),
    "link": v.tautan,
}


def pastikan_baris(con, tgl: str) -> None:
    """Di dalam transaksi pemanggil. Baris baru memakai jam dan tema bawaan hari itu."""
    if not con.execute("SELECT 1 FROM story WHERE tgl = ?", (tgl,)).fetchone():
        db.sisipkan(con, "story", {"tgl": tgl, **layanan_pengaturan.bawaan_story(con, tgl)})


def ubah(con, tgl: str, data: dict) -> None:
    tgl = v.tanggal("tgl", tgl)
    bersih = v.bersihkan(data, SPEK_STORY)
    with db.transaksi(con):
        pastikan_baris(con, tgl)
        db.perbarui(con, "story", bersih, {"tgl": tgl})
