"""YouTube Analytics (baca saja): rata-rata ditonton dan subscriber baru per video.
Videonya sendiri dan angka publiknya diambil sambung_youtube."""

from . import api_analitik, db, layanan_insight, sasaran, token_analitik
from .galat import GalatLayanan
from .konteks_sambungan import Konteks, Tarikan, nama_publik
from .video_youtube import id_video

HENTIKAN = ("ditolak", "kuota")  # panggilan berikutnya hampir pasti gagal juga
MAKS_PUTUS = 3  # gangguan jaringan berturut-turut; satu video bermasalah tidak menahan yang lain


def _catat(k: Konteks, daftar_konten, nilai: dict) -> None:
    with db.sambungan(k.jalur_db) as con:
        for konten_id in daftar_konten:
            layanan_insight.gabung_konten(con, konten_id, "yt", nilai)


def _semua_video(k: Konteks, token: str) -> str:
    """Kode galat bila ada yang gagal; tiap video dicatat begitu didapat."""
    galat, terisi, putus = "", 0, 0
    tujuan = sasaran.sasaran(k.jalur_db, "yt", id_video, hari=None)
    for video, daftar_konten in tujuan.items():
        if k.berhenti.is_set():
            return galat
        try:
            nilai = api_analitik.laporan_video(k.jaringan, token, video)
        except GalatLayanan as kejadian:
            galat = kejadian.kode
            putus = putus + 1 if galat == "jaringan" else 0
            if galat in HENTIKAN or putus >= MAKS_PUTUS:
                return galat
            continue
        putus = 0
        if nilai:
            terisi += 1
            _catat(k, daftar_konten, nilai)
    return galat or ("analitik_kosong" if tujuan and not terisi else "")


def ambil(k: Konteks, kunci, lapor) -> Tarikan:
    token = token_analitik.akses(k, kunci)
    judul = nama_publik((api_analitik.kanal(k.jaringan, token).get("snippet") or {}).get("title"))
    lapor(judul)
    return Tarikan(identitas=judul, galat=_semua_video(k, token))
