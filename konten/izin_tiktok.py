"""Langkah izin akun TikTok (`kelola.py tiktok`), dijalankan Pemilik di server sekali per 180 hari.
Kode izin, token, dan secret tidak pernah dicetak."""

import re
import time
from pathlib import Path
from urllib.parse import urlencode

from . import api_tiktok, izin_akun, token_tiktok
from .galat import PESAN_LAYANAN, Galat, GalatLayanan
from .konteks_sambungan import nama_publik
from .kunci_env import Isian

ALAMAT_IZIN = "https://www.tiktok.com/v2/auth/authorize/"
IZIN = ("user.info.basic", "user.info.stats", "video.list")
AJAKAN = "Buka alamat ini di browser, masuk dengan akun TikTok yang mau disambungkan, lalu setujui:"


def alamat_izin(kunci: str, penanda: str) -> str:
    return ALAMAT_IZIN + "?" + urlencode({
        "client_key": kunci, "scope": ",".join(IZIN), "response_type": "code",
        "redirect_uri": izin_akun.ALAMAT_BALIK, "state": penanda})


def _tukar(jaringan, kunci, kode: str) -> token_tiktok.Token:
    """Token hanya dipakai bila ketiga izin diberikan."""
    jawab = api_tiktok.minta_token(jaringan, {
        "client_key": kunci.kunci, "client_secret": kunci.rahasia, "code": kode,
        "grant_type": "authorization_code", "redirect_uri": izin_akun.ALAMAT_BALIK})
    diberikan = set(re.split(r"[,\s]+", str(jawab.get("scope"))))
    kurang = [izin for izin in IZIN if izin not in diberikan]
    if kurang:
        raise Galat(409, f"Izin belum lengkap, kurang: {', '.join(kurang)}. Ulangi dan setujui semuanya.")
    return token_tiktok.dari_jawaban(jawab, token_tiktok.asal(kunci.kunci), int(time.time()))


def _sapa(jaringan, token: str) -> None:
    try:
        nama = nama_publik(api_tiktok.akun(jaringan, token).get("display_name"))
    except GalatLayanan as kejadian:
        print(f"Izin tersimpan, tetapi nama akun belum bisa diambil. {PESAN_LAYANAN[kejadian.kode]}")
        return
    print(f"Tersambung sebagai {nama or '(tanpa nama)'}.")


def jalankan(dir_data: Path, isian: Isian, jaringan) -> None:
    kunci = izin_akun.wajib_kunci(isian, "TikTok", "KONTEN_TT_KUNCI, KONTEN_TT_RAHASIA")
    kode = izin_akun.minta_kode("TikTok", AJAKAN, lambda penanda: alamat_izin(kunci.kunci, penanda))
    try:
        token = _tukar(jaringan, kunci, kode)
    except GalatLayanan as kejadian:
        pesan = f"{PESAN_LAYANAN[kejadian.kode]} Ulangi dari awal; kode izin hanya berlaku sekali."
        raise Galat(502, pesan) from None
    token_tiktok.simpan(dir_data, token)
    _sapa(jaringan, token.akses)
