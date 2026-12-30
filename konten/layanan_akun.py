"""Akun tim: dibuat dan diubah Pemilik; tiap orang boleh mengganti sandinya sendiri."""

import sqlite3

from . import auth, db
from . import validasi as v
from .galat import Galat, tidak_ada
from .sandi import SANDI_MAKS, buat_hash, cocok, periksa_sandi_baru

PERAN = ("pemilik", "tim")


def periksa_nama(nama_kolom, nilai) -> str:
    bersih = v.teks(auth.NAMA_MAKS, wajib=True)(nama_kolom, nilai)
    if not bersih.isprintable():
        raise Galat(400, f"{nama_kolom}: memuat karakter yang tidak sah.")
    return bersih


SPEK_BARU = {"nama": periksa_nama, "peran": v.pilihan(*PERAN), "sandi": periksa_sandi_baru}
SPEK_UBAH = {"peran": v.pilihan(*PERAN), "aktif": v.boolean, "sandi": periksa_sandi_baru}


def wajib_pemilik(saya) -> None:
    if saya.peran != "pemilik":
        raise Galat(403, "Hanya Pemilik yang boleh melakukan ini.")


def daftar(con) -> dict:
    baris = con.execute("SELECT id, nama, peran, aktif, terakhir_masuk FROM pengguna ORDER BY id")
    return {"akun": [{**dict(b), "aktif": bool(b["aktif"])} for b in baris]}


def tambah(con, nama: str, peran: str, sandi: str) -> None:
    nilai = {"nama": nama, "nama_kunci": nama.casefold(), "peran": peran, "sandi_hash": buat_hash(sandi)}
    try:
        with db.transaksi(con):
            db.sisipkan(con, "pengguna", nilai)
    except sqlite3.IntegrityError:
        raise Galat(409, "Nama akun itu sudah dipakai.") from None


def buat(con, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_BARU, wajib=tuple(SPEK_BARU))
    tambah(con, bersih["nama"], bersih["peran"], bersih["sandi"])


def ubah(con, akun_id: int, data: dict) -> None:
    bersih = v.bersihkan(data, SPEK_UBAH)
    hash_baru = buat_hash(bersih["sandi"]) if "sandi" in bersih else None
    with db.transaksi(con):
        akun = con.execute("SELECT * FROM pengguna WHERE id = ?", (akun_id,)).fetchone()
        if not akun:
            raise tidak_ada("Akun")
        peran = bersih.get("peran", akun["peran"])
        aktif = int(bersih.get("aktif", akun["aktif"]))
        _lindungi_pemilik_terakhir(con, akun, peran, aktif)
        nilai = {"peran": peran, "aktif": aktif, "sandi_hash": hash_baru or akun["sandi_hash"]}
        db.perbarui(con, "pengguna", nilai, {"id": akun_id})
        if any(nilai[k] != akun[k] for k in nilai):
            auth.cabut_sesi(con, akun_id)


def _lindungi_pemilik_terakhir(con, akun, peran: str, aktif: int) -> None:
    if akun["peran"] != "pemilik" or not akun["aktif"] or (peran == "pemilik" and aktif):
        return
    lain = con.execute(
        "SELECT 1 FROM pengguna WHERE peran = 'pemilik' AND aktif = 1 AND id <> ?", (akun["id"],)
    ).fetchone()
    if not lain:
        raise Galat(409, "Pemilik aktif terakhir tidak bisa dinonaktifkan atau diturunkan.")


def ganti_sandi(con, pembatas, saya, data: dict, ip: str) -> None:
    """Ganti sandi sendiri. Sesi lain milik akun ini dicabut."""
    if saya.peran == "token":
        raise Galat(403, "Token API tidak bisa mengganti sandi.")
    lama = data.get("lama")
    if set(data) != {"lama", "baru"} or not isinstance(lama, str):
        raise Galat(400, "Isi sandi lama dan sandi baru.")
    baru = periksa_sandi_baru("baru", data["baru"])
    tiket = pembatas.ambil(saya.nama, ip)
    akun = con.execute("SELECT sandi_hash FROM pengguna WHERE id = ?", (saya.pengguna_id,)).fetchone()
    if len(lama) > SANDI_MAKS or not cocok(lama, akun["sandi_hash"]):
        raise Galat(400, "Sandi lama salah.")
    pembatas.batalkan(tiket)
    hash_baru = buat_hash(baru)
    with db.transaksi(con):
        syarat = {"id": saya.pengguna_id, "sandi_hash": akun["sandi_hash"]}
        if not db.perbarui(con, "pengguna", {"sandi_hash": hash_baru}, syarat):
            raise Galat(409, "Sandi baru saja diubah. Silakan masuk lagi.")
        auth.cabut_sesi(con, saya.pengguna_id, kecuali=saya.sesi_hash)


def atur_sandi(con, nama: str, sandi: str) -> None:
    """Untuk CLI: Pemilik membuatkan sandi baru."""
    hash_baru = buat_hash(periksa_sandi_baru("sandi", sandi))
    with db.transaksi(con):
        akun = con.execute("SELECT id FROM pengguna WHERE nama_kunci = ?", (nama.casefold(),)).fetchone()
        if not akun:
            raise tidak_ada("Akun")
        db.perbarui(con, "pengguna", {"sandi_hash": hash_baru}, {"id": akun["id"]})
        auth.cabut_sesi(con, akun["id"])
