"""Kampanye iklan. Dana dan status hanya boleh diubah Pemilik."""

import json

from . import db, layanan_pengaturan
from . import validasi as v
from .galat import Galat

DISETUJUI = "Dana disetujui"
STATUS_KAMPANYE = ("Menunggu dana", DISETUJUI, "Jalan")
KHUSUS_PEMILIK = {"dana_harian", "lama_hari", "status"}
SPEK_KAMPANYE = {
    "nama": v.teks(200),
    "tujuan": v.teks(2000),
    "pesan": v.daftar(v.teks(500, wajib=True), maks=10),
    "dana_harian": v.atau_null(v.bulat(0)),
    "lama_hari": v.atau_null(v.bulat(1, 365)),
    "status": v.pilihan(*STATUS_KAMPANYE),
}


def ubah(con, saya, data: dict) -> None:
    if saya.peran != "pemilik" and KHUSUS_PEMILIK & set(data):
        raise Galat(403, "Hanya Pemilik yang boleh mengubah dana dan status kampanye.")
    bersih = v.bersihkan(data, SPEK_KAMPANYE)
    if bersih.get("status") == "Jalan":
        raise Galat(409, "Iklan belum bisa dijalankan: Meta belum tersambung.")
    with db.transaksi(con):
        _periksa_batas(con, bersih)
        _periksa_persetujuan(con, bersih)
        simpan(con, bersih)


def _periksa_batas(con, bersih: dict) -> None:
    """Dana yang dikirim, dan dana pada persetujuan BARU, tidak boleh melewati batas harian.
    Persetujuan yang sudah ada tidak diutak-atik saat batas diturunkan."""
    lama = con.execute("SELECT dana_harian, status FROM kampanye WHERE id = 1").fetchone()
    persetujuan_baru = bersih.get("status") == DISETUJUI and lama["status"] != DISETUJUI
    dana = bersih.get("dana_harian", lama["dana_harian"] if persetujuan_baru else None)
    batas = layanan_pengaturan.tersimpan(con)["iklan"]["batas_harian"]
    if dana is not None and dana > batas:
        raise Galat(400, "Dana harian melebihi batas Rp" + f"{batas:,}".replace(",", ".") + ".")


def _periksa_persetujuan(con, bersih: dict) -> None:
    """Yang disetujui adalah nominal tertentu: harus lengkap, dan terkunci sampai dibatalkan."""
    lama = dict(con.execute("SELECT dana_harian, lama_hari, status FROM kampanye WHERE id = 1").fetchone())
    baru = {k: bersih.get(k, lama[k]) for k in lama}
    if baru["status"] != DISETUJUI:
        return
    if lama["status"] == DISETUJUI and baru != lama:
        raise Galat(409, "Dana sudah disetujui. Batalkan persetujuan dulu untuk mengubahnya.")
    if not baru["dana_harian"] or not baru["lama_hari"]:
        raise Galat(400, "Isi dana per hari dan lama hari dulu.")


def simpan(con, bersih: dict) -> None:
    """Di dalam transaksi pemanggil."""
    nilai = {**bersih, "pesan": json.dumps(bersih["pesan"])} if "pesan" in bersih else bersih
    db.perbarui(con, "kampanye", nilai, {"id": 1})
