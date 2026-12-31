"""Panggilan Google dengan izin pemilik kanal: token OAuth, nama kanal, dan YouTube Analytics API."""

from urllib.parse import urlencode

from . import api_youtube, waktu
from .galat import GalatLayanan
from .jaringan import kode_http
from .konteks_sambungan import daftar_objek

HOST_TOKEN = "oauth2.googleapis.com"
HOST = "youtubeanalytics.googleapis.com"
JALUR_TOKEN = "/token"
JALUR_KANAL = "/youtube/v3/channels"
JALUR_LAPORAN = "/v2/reports"
MULAI = "2005-01-01"  # sebelum YouTube ada, jadi mencakup seluruh umur video
KOLOM = {"averageViewPercentage": "tonton", "subscribersGained": "subs"}
KODE_TOKEN = {"invalid_grant": "izin_analitik", "invalid_client": "ditolak", "unauthorized_client": "ditolak"}


def minta_token(jaringan, isian: dict) -> dict:
    """Menukar kode izin atau meminta token akses baru, tergantung isian."""
    jawaban = jaringan.minta("POST", HOST_TOKEN, JALUR_TOKEN,
                             header={"Content-Type": "application/x-www-form-urlencoded"},
                             badan=urlencode(isian).encode("ascii"))
    if jawaban.status == 200:
        return jawaban.objek()
    try:
        sebab = jawaban.objek().get("error")
    except GalatLayanan:
        sebab = None
    raise GalatLayanan(KODE_TOKEN.get(sebab if isinstance(sebab, str) else None) or kode_http(jawaban.status))


def _minta(jaringan, token: str, host: str, jalur: str, query) -> dict:
    jawaban = jaringan.minta("GET", host, jalur, query=query, header={"Authorization": f"Bearer {token}"})
    if jawaban.status != 200:
        raise GalatLayanan(api_youtube.kode_galat(jawaban))
    return jawaban.objek()


def kanal(jaringan, token: str) -> dict:
    """Kanal milik akun yang memberi izin."""
    isi = _minta(jaringan, token, api_youtube.HOST, JALUR_KANAL, (("part", "snippet"), ("mine", "true")))
    items = daftar_objek(isi.get("items"))
    if not items:
        raise GalatLayanan("tidak_ketemu")
    return items[0]


def _angka(nilai) -> float | int | None:
    return nilai if type(nilai) in (int, float) and 0 <= nilai <= 10**12 else None


def laporan_video(jaringan, token: str, video: str) -> dict:
    """{kolom insight: angka} sepanjang umur video; kosong bila YouTube belum punya datanya.
    Satu video per panggilan: laporan banyak video tidak memuat averageViewPercentage."""
    isi = _minta(jaringan, token, HOST, JALUR_LAPORAN, (
        ("ids", "channel==MINE"), ("startDate", MULAI), ("endDate", waktu.hari_ini()),
        ("metrics", ",".join(("views", *KOLOM))), ("filters", f"video=={video}")))
    nama = [k.get("name") for k in daftar_objek(isi.get("columnHeaders"))]
    baris = isi.get("rows")
    if not baris:
        return {}
    if not isinstance(baris, list) or not isinstance(baris[0], list) or len(baris[0]) != len(nama):
        raise GalatLayanan("jawaban")
    angka = {n: _angka(a) for n, a in zip(nama, baris[0], strict=True) if isinstance(n, str)}
    if not angka.get("views"):
        return {}  # tanpa tayangan, rata-rata 0% bukan hasil sungguhan
    tonton, subs = (angka.get(k) for k in KOLOM)
    hasil = {"tonton": None if tonton is None else round(tonton, 1), "subs": None if subs is None else int(subs)}
    return {k: n for k, n in hasil.items() if n is not None}
