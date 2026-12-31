"""Langkah izin akun TikTok (`kelola.py tiktok`), dijalankan Pemilik di server sekali per 180 hari.
Kode izin, token, dan secret tidak pernah dicetak."""

import getpass
import re
import secrets
import time
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from . import api_tiktok, token_tiktok
from .galat import PESAN_LAYANAN, Galat, GalatLayanan
from .konteks_sambungan import nama_publik
from .kunci_env import KOSONG, TIDAK_LENGKAP, Isian

ALAMAT_IZIN = "https://www.tiktok.com/v2/auth/authorize/"
ALAMAT_BALIK = "https://konten.jagomat.id/"  # harus sama persis dengan Redirect URI di Login Kit
IZIN = ("user.info.basic", "user.info.stats", "video.list")
POLA_GALAT = re.compile(r"[a-z_]{1,50}")


def alamat_izin(kunci: str, penanda: str) -> str:
    return ALAMAT_IZIN + "?" + urlencode({
        "client_key": kunci, "scope": ",".join(IZIN), "response_type": "code",
        "redirect_uri": ALAMAT_BALIK, "state": penanda})


def kode_izin(alamat: str, penanda: str) -> str:
    """Kode dari alamat balik; penanda memastikan jawabannya untuk percobaan ini."""
    try:
        isi = parse_qs(urlsplit(alamat.strip()).query)
    except ValueError:
        raise Galat(400, "Alamat itu tidak terbaca. Ulangi dari awal.") from None
    if "error" in isi:
        sebab = isi["error"][0] if POLA_GALAT.fullmatch(isi["error"][0]) else "tanpa keterangan"
        raise Galat(400, f"TikTok tidak memberi izin: {sebab}.")
    if not secrets.compare_digest(isi.get("state", [""])[0].encode(), penanda.encode()):
        raise Galat(400, "Alamat itu bukan dari percobaan ini. Ulangi dari awal.")
    if not isi.get("code"):
        raise Galat(400, "Tidak ada kode di alamat itu. Salin alamat lengkapnya.")
    return isi["code"][0]


def _wajib_kunci(isian: Isian):
    if isian.keadaan == KOSONG:
        raise Galat(409, "Kunci TikTok belum terpasang (KONTEN_TT_KUNCI, KONTEN_TT_RAHASIA). "
                         "Jalankan isi-kunci.sh lalu docker compose up -d.")
    if isian.keadaan == TIDAK_LENGKAP:
        raise Galat(409, "Kunci TikTok belum lengkap atau bentuknya salah. Jalankan isi-kunci.sh lagi.")
    return isian.nilai


def _tanya_alamat() -> str:
    try:
        return getpass.getpass("\nTempel alamat itu di sini (tidak tampil): ")
    except (KeyboardInterrupt, EOFError):
        raise Galat(400, "Dibatalkan.") from None


def _minta_kode(kunci) -> str:
    penanda = secrets.token_urlsafe(16)
    print("1. Buka alamat ini di browser, masuk dengan akun TikTok yang mau disambungkan, lalu setujui:\n")
    print(alamat_izin(kunci.kunci, penanda))
    print("\n2. Browser akan pindah ke konten.jagomat.id. Salin seluruh alamatnya dari kolom alamat.",
          flush=True)
    return kode_izin(_tanya_alamat(), penanda)


def _tukar(jaringan, kunci, kode: str) -> token_tiktok.Token:
    """Token hanya dipakai bila ketiga izin diberikan."""
    jawab = api_tiktok.minta_token(jaringan, {
        "client_key": kunci.kunci, "client_secret": kunci.rahasia, "code": kode,
        "grant_type": "authorization_code", "redirect_uri": ALAMAT_BALIK})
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
    kunci = _wajib_kunci(isian)
    try:
        token = _tukar(jaringan, kunci, _minta_kode(kunci))
    except GalatLayanan as kejadian:
        pesan = f"{PESAN_LAYANAN[kejadian.kode]} Ulangi dari awal; kode izin hanya berlaku sekali."
        raise Galat(502, pesan) from None
    token_tiktok.simpan(dir_data, token)
    _sapa(jaringan, token.akses)
