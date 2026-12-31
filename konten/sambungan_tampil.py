"""Bentuk status sambungan untuk tampilan. Hanya kolom yang disebut di sini yang keluar."""

from datetime import date

from .galat import PESAN_LAYANAN
from .kunci_env import KOSONG, TIDAK_LENGKAP

URUTAN = ("r2", "instagram", "tiktok", "youtube", "analitik", "meta")
PERINGATAN = {
    "token_habis": "Token habis tanggal {}. Buat token baru lalu pasang di server.",
    "izin_habis": "Izin TikTok habis tanggal {}. Jalankan ulang langkah izin di server.",
}
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember")


def status(isian, baris: dict) -> str:
    """belum | tidak_lengkap | menunggu | tersambung | ditolak"""
    if isian is None or isian.keadaan == KOSONG:
        return "belum"
    if isian.keadaan == TIDAK_LENGKAP:
        return "tidak_lengkap"
    return baris.get("keadaan") or "menunggu"


def _peringatan(kode: str) -> str:
    jenis, _, tanggal = kode.partition(":")
    if jenis not in PERINGATAN:
        return ""
    hari = date.fromisoformat(tanggal)
    return PERINGATAN[jenis].format(f"{hari.day} {BULAN[hari.month - 1]} {hari.year}")


def _khusus(nama: str, data: dict) -> dict:
    if nama == "r2":
        return {"salinan": {k: data.get(k) for k in ("tersalin", "total", "cadangan")}}
    if nama == "meta":
        return {"iklan": data.get("iklan"), "mata_uang": data.get("mata_uang", "")}
    return {}


def satu(nama: str, isian, baris: dict, sedang: bool) -> dict:
    keadaan = status(isian, baris)
    ada = keadaan not in ("belum", "tidak_lengkap")
    dasar = {
        "status": keadaan,
        "sedang": sedang,
        "identitas": baris.get("identitas", "") if keadaan == "tersambung" else "",
        "berhasil": baris.get("berhasil") if ada else None,
        "galat": PESAN_LAYANAN.get(baris.get("galat", ""), "") if ada else "",
        "peringatan": _peringatan(baris.get("peringatan", "")) if ada else "",
    }
    return {**dasar, **_khusus(nama, baris.get("data", {}) if keadaan == "tersambung" else {})}
