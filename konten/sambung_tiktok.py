"""TikTok (baca saja): followers, video sebagai konten, serta tayangan, suka, komentar, dan dibagikan.
Simpan dan lama tonton tidak tersedia, jadi tetap diisi manual."""

from . import api_tiktok, arsip_salinan, db, layanan_insight, salinan_otomatis, sasaran, token_tiktok
from .galat import GalatLayanan
from .konteks_sambungan import Konteks, Tarikan, bilangan, daftar_objek, nama_publik
from .video_tiktok import SUMBER, id_video, link_asing, nomor_butir, postingan

PER_HALAMAN = 20
MAKS_HALAMAN = 50  # 1.000 video terbaru
KOLOM = {"view_count": "view", "like_count": "like", "comment_count": "komen", "share_count": "bagi"}


def _video(k: Konteks, token: str) -> tuple[list[dict], str]:
    """(butir video, kode galat bila daftarnya tidak lengkap). Gagal di halaman pertama dilempar."""
    hasil, penanda, terpakai = [], None, set()
    while len(terpakai) < MAKS_HALAMAN and not k.berhenti.is_set():
        terpakai.add(penanda)
        lanjut = {} if penanda is None else {"cursor": penanda}
        try:
            data = api_tiktok.halaman_video(k.jaringan, token, {"max_count": PER_HALAMAN, **lanjut})
        except GalatLayanan as kejadian:
            if penanda is None:
                raise
            return hasil, kejadian.kode
        hasil = [*hasil, *daftar_objek(data.get("videos"))]
        penanda = data.get("cursor")
        if data.get("has_more") is not True or type(penanda) is not int or penanda in terpakai:
            break
    return hasil, ""


def _catat_angka(k: Konteks, daftar: list[dict]) -> None:
    """Semua umur: angkanya sudah ikut di daftar video, jadi tidak ada panggilan tambahan."""
    tujuan = sasaran.sasaran(k.jalur_db, "tt", id_video, hari=None)
    with db.sambungan(k.jalur_db) as con:
        for butir in daftar:
            nilai = {kita: bilangan(butir.get(asal)) for asal, kita in KOLOM.items()}
            for konten_id in tujuan.get(nomor_butir(butir), ()):
                layanan_insight.gabung_konten(con, konten_id, "tt", nilai)


def _catat(k: Konteks, daftar: list[dict]) -> None:
    calon = (postingan(b) for b in daftar)
    salinan_otomatis.catat_baru(k.jalur_db, SUMBER, [p for p in calon if p])
    arsip_salinan.arsipkan(k.jalur_db, SUMBER)
    _catat_angka(k, daftar)


def ambil(k: Konteks, kunci, lapor) -> Tarikan:
    token, peringatan = token_tiktok.akses(k, kunci)
    akun = api_tiktok.akun(k.jaringan, token)
    nama = nama_publik(akun.get("display_name"))
    lapor(nama)
    sasaran.catat_pengikut(k.jalur_db, "tt", bilangan(akun.get("follower_count")))
    daftar, galat = _video(k, token)
    _catat(k, daftar)
    if not galat and any(link_asing(b) for b in daftar):
        galat = "jawaban"  # video yang tidak bisa dicatat tidak boleh hilang diam-diam
    return Tarikan(identitas=nama, galat=galat, peringatan=peringatan)
