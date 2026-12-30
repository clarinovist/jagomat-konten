"""Masuk, sesi peramban, dan token API. Token disimpan hanya sebagai SHA-256."""

import hashlib
import secrets
import time
from dataclasses import dataclass

from . import db, waktu
from .galat import Galat
from .sandi import SANDI_MAKS, cocok

UMUR_SESI_DETIK = 30 * 24 * 60 * 60
NAMA_MAKS = 50
PESAN_GAGAL = "Nama atau sandi salah."


@dataclass(frozen=True)
class Identitas:
    nama: str
    peran: str
    pengguna_id: int | None = None
    sesi_hash: str | None = None


def ringkas(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8", "surrogatepass")).hexdigest()


def _baca_isian(data: dict) -> tuple[str, str]:
    nama, sandi = data.get("nama"), data.get("sandi")
    if not isinstance(nama, str) or not isinstance(sandi, str) or not nama.strip() or not sandi:
        raise Galat(400, "Nama dan sandi wajib diisi.")
    nama = nama.strip()
    if len(nama) > NAMA_MAKS or len(sandi) > SANDI_MAKS or not nama.isprintable():
        raise Galat(401, PESAN_GAGAL)
    return nama, sandi


def masuk(con, pembatas, data: dict, ip: str) -> str:
    """Kembalikan token sesi baru."""
    nama, sandi = _baca_isian(data)
    tiket = pembatas.ambil(nama, ip)
    akun = con.execute("SELECT * FROM pengguna WHERE nama_kunci = ?", (nama.casefold(),)).fetchone()
    benar = cocok(sandi, akun["sandi_hash"] if akun else None)
    if not benar or not akun["aktif"]:
        raise Galat(401, PESAN_GAGAL)
    token = _buat_sesi(con, akun)
    pembatas.batalkan(tiket)
    return token


def _buat_sesi(con, akun) -> str:
    token = secrets.token_urlsafe(32)
    kini = int(time.time())
    with db.transaksi(con):
        # Diperiksa lagi: sandi atau status bisa berubah selagi scrypt berjalan.
        sah = con.execute(
            "SELECT 1 FROM pengguna WHERE id = ? AND aktif = 1 AND sandi_hash = ?",
            (akun["id"], akun["sandi_hash"]),
        ).fetchone()
        if not sah:
            raise Galat(401, PESAN_GAGAL)
        con.execute("DELETE FROM sesi WHERE kedaluwarsa <= ?", (kini,))
        sesi = {"hash": ringkas(token), "pengguna_id": akun["id"], "kedaluwarsa": kini + UMUR_SESI_DETIK}
        db.sisipkan(con, "sesi", sesi)
        db.perbarui(con, "pengguna", {"terakhir_masuk": waktu.cap_waktu()}, {"id": akun["id"]})
    return token


def dari_sesi(con, token: str) -> Identitas | None:
    baris = con.execute(
        """SELECT p.id, p.nama, p.peran, s.hash FROM sesi s JOIN pengguna p ON p.id = s.pengguna_id
           WHERE s.hash = ? AND s.kedaluwarsa > ? AND p.aktif = 1""",
        (ringkas(token), int(time.time())),
    ).fetchone()
    return Identitas(baris["nama"], baris["peran"], baris["id"], baris["hash"]) if baris else None


def dari_token_api(con, token: str) -> Identitas | None:
    baris = con.execute("SELECT nama FROM token_api WHERE hash = ?", (ringkas(token),)).fetchone()
    return Identitas(baris["nama"], "token") if baris else None


def keluar(con, saya: Identitas) -> None:
    if saya.sesi_hash:
        with db.transaksi(con):
            con.execute("DELETE FROM sesi WHERE hash = ?", (saya.sesi_hash,))


def cabut_sesi(con, pengguna_id: int, kecuali: str | None = None) -> None:
    """Dipanggil di dalam transaksi pemanggil."""
    con.execute("DELETE FROM sesi WHERE pengguna_id = ? AND hash IS NOT ?", (pengguna_id, kecuali))


def buat_token_api(con, nama: str) -> str:
    """Token baru untuk nama itu; token lama dengan nama sama tidak berlaku lagi."""
    token = secrets.token_urlsafe(32)
    with db.transaksi(con):
        con.execute(
            """INSERT INTO token_api (nama_kunci, nama, hash) VALUES (?, ?, ?)
               ON CONFLICT (nama_kunci) DO UPDATE SET nama = excluded.nama, hash = excluded.hash""",
            (nama.casefold(), nama, ringkas(token)),
        )
    return token
