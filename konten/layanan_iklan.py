"""Bahan iklan: teks dan dua slot berkas (feed, tegak)."""

from . import berkas, db, layanan_pengaturan
from . import validasi as v
from .galat import tidak_ada

SLOT = ("feed", "tegak")
SPEK_IKLAN = {
    "judul": v.teks(200, wajib=True),
    "pesan_ke": v.bulat(0, 20),
    "format": v.pilihan("Gambar", "Video"),
    "teks": v.teks(5000),
    "judul_iklan": v.teks(200),
    "tombol": v.teks(50),
    "link": v.tautan,
}


def sisipkan(con, data: dict) -> int:
    """Di dalam transaksi pemanggil. link yang tidak dikirim diambil dari pengaturan."""
    bersih = v.bersihkan(data, SPEK_IKLAN, wajib=("judul",))
    bawaan = {"link": layanan_pengaturan.tersimpan(con)["iklan"]["link"]}
    return db.sisipkan(con, "iklan", {**bawaan, **bersih})


def buat(con, data: dict) -> None:
    with db.transaksi(con):
        sisipkan(con, data)


def pastikan(con, iklan_id: int) -> None:
    if not con.execute("SELECT 1 FROM iklan WHERE id = ?", (iklan_id,)).fetchone():
        raise tidak_ada("Iklan")


def ubah(con, iklan_id: int, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_IKLAN)
    with db.transaksi(con):
        pastikan(con, iklan_id)
        db.perbarui(con, "iklan", bersih, {"id": iklan_id})


def hapus(con, penyimpanan, iklan_id: int) -> None:
    with db.transaksi(con):
        pastikan(con, iklan_id)
        kunci = berkas.lepas(con, "iklan_id = ?", (iklan_id,))
        con.execute("DELETE FROM iklan WHERE id = ?", (iklan_id,))
    berkas.bersihkan(con, penyimpanan, kunci)
