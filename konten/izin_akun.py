"""Bagian langkah izin yang sama untuk TikTok dan YouTube: Pemilik membuka alamat izin di browser,
lalu menempel alamat baliknya di terminal. Kode izin tidak pernah dicetak."""

import getpass
import re
import secrets
from urllib.parse import parse_qs, urlsplit

from .galat import Galat
from .kunci_env import KOSONG, TIDAK_LENGKAP, Isian

ALAMAT_BALIK = "https://konten.jagomat.id/"  # harus sama persis dengan Redirect URI di situs layanan
POLA_GALAT = re.compile(r"[a-z_]{1,50}")


def kode_izin(alamat: str, penanda: str, layanan: str) -> str:
    """Kode dari alamat balik; penanda memastikan jawabannya untuk percobaan ini."""
    try:
        isi = parse_qs(urlsplit(alamat.strip()).query)
    except ValueError:
        raise Galat(400, "Alamat itu tidak terbaca. Ulangi dari awal.") from None
    if "error" in isi:
        sebab = isi["error"][0] if POLA_GALAT.fullmatch(isi["error"][0]) else "tanpa keterangan"
        raise Galat(400, f"{layanan} tidak memberi izin: {sebab}.")
    if not secrets.compare_digest(isi.get("state", [""])[0].encode(), penanda.encode()):
        raise Galat(400, "Alamat itu bukan dari percobaan ini. Ulangi dari awal.")
    if not isi.get("code"):
        raise Galat(400, "Tidak ada kode di alamat itu. Salin alamat lengkapnya.")
    return isi["code"][0]


def wajib_kunci(isian: Isian, layanan: str, variabel: str):
    if isian.keadaan == KOSONG:
        raise Galat(409, f"Kunci {layanan} belum terpasang ({variabel}). "
                         "Jalankan isi-kunci.sh lalu docker compose up -d.")
    if isian.keadaan == TIDAK_LENGKAP:
        raise Galat(409, f"Kunci {layanan} belum lengkap atau bentuknya salah. Jalankan isi-kunci.sh lagi.")
    return isian.nilai


def _tanya_alamat() -> str:
    try:
        return getpass.getpass("\nTempel alamat itu di sini (tidak tampil): ")
    except (KeyboardInterrupt, EOFError):
        raise Galat(400, "Dibatalkan.") from None


def minta_kode(layanan: str, ajakan: str, susun_alamat) -> str:
    """susun_alamat(penanda) -> alamat izin yang dibuka Pemilik."""
    penanda = secrets.token_urlsafe(16)
    print(f"1. {ajakan}\n")
    print(susun_alamat(penanda))
    print("\n2. Browser akan pindah ke konten.jagomat.id. Salin seluruh alamatnya dari kolom alamat.",
          flush=True)
    return kode_izin(_tanya_alamat(), penanda, layanan)
