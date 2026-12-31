"""Langkah izin YouTube Analytics (`kelola.py youtube`), dijalankan Pemilik di server sekali.
Kode izin, token, dan secret tidak pernah dicetak."""

from pathlib import Path
from urllib.parse import urlencode

from . import api_analitik, izin_akun, token_analitik
from .galat import PESAN_LAYANAN, Galat, GalatLayanan
from .konteks_sambungan import nama_publik
from .kunci_env import Isian

LAYANAN = "YouTube Analytics"
ALAMAT_IZIN = "https://accounts.google.com/o/oauth2/v2/auth"
AWALAN_IZIN = "https://www.googleapis.com/auth/"
IZIN = ("yt-analytics.readonly", "youtube.readonly")
AJAKAN = "Buka alamat ini di browser, pilih akun dan kanal YouTube yang mau disambungkan, lalu setujui:"


def alamat_izin(id_klien: str, penanda: str) -> str:
    """offline + consent: Google selalu memberi refresh token, juga saat izin diulang."""
    return ALAMAT_IZIN + "?" + urlencode({
        "client_id": id_klien, "redirect_uri": izin_akun.ALAMAT_BALIK, "response_type": "code",
        "scope": " ".join(AWALAN_IZIN + i for i in IZIN), "access_type": "offline",
        "prompt": "consent select_account", "state": penanda})


def _tukar(jaringan, kunci, kode: str) -> tuple[str, str]:
    """(token akses, refresh token); hanya bila kedua izin diberikan."""
    jawab = api_analitik.minta_token(jaringan, {
        "client_id": kunci.id_klien, "client_secret": kunci.rahasia, "code": kode,
        "grant_type": "authorization_code", "redirect_uri": izin_akun.ALAMAT_BALIK})
    diberikan = set(str(jawab.get("scope")).split())
    kurang = [i for i in IZIN if AWALAN_IZIN + i not in diberikan]
    if kurang:
        raise Galat(409, f"Izin belum lengkap, kurang: {', '.join(kurang)}. Ulangi dan centang semuanya.")
    akses, segar = jawab.get("access_token"), jawab.get("refresh_token")
    if not token_analitik.token_sah(akses) or not token_analitik.token_sah(segar):
        raise GalatLayanan("jawaban")
    return akses, segar


def jalankan(dir_data: Path, isian: Isian, jaringan) -> None:
    """Izin baru disimpan sesudah terbukti punya kanal, supaya akun yang salah tidak tersimpan."""
    kunci = izin_akun.wajib_kunci(isian, LAYANAN, "KONTEN_YA_ID, KONTEN_YA_RAHASIA")
    kode = izin_akun.minta_kode("Google", AJAKAN, lambda penanda: alamat_izin(kunci.id_klien, penanda))
    try:
        akses, segar = _tukar(jaringan, kunci, kode)
        judul = nama_publik((api_analitik.kanal(jaringan, akses).get("snippet") or {}).get("title"))
    except GalatLayanan as kejadian:
        pesan = ("Akun itu tidak punya kanal YouTube." if kejadian.kode == "tidak_ketemu"
                 else PESAN_LAYANAN[kejadian.kode])
        raise Galat(502, f"{pesan} Ulangi dari awal; kode izin hanya berlaku sekali.") from None
    token_analitik.simpan(dir_data, kunci, segar)
    print(f"Tersambung ke kanal {judul or '(tanpa nama)'}.")
